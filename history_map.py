"""One immutable lookup table per local paginated history snapshot.

A rollout ordinal is a persistent sequence number, not a line number. Keep
ordinals unchanged and translate only byte offsets when compacting the file.
"""
from collections import defaultdict


def require(ok, msg='记录格式不匹配，未修改'):
    if not ok:
        raise ValueError(msg)


def owner(record):
    p = record['payload']
    direct = p.get('turn_id')
    meta = p.get('internal_chat_message_metadata_passthrough') or {}
    nested = meta.get('turn_id') if record['type'] == 'response_item' else None
    require(not direct or not nested or direct == nested, '同一条记录的轮次编号冲突，未修改')
    return direct or nested


def background_event(record):
    p = record['payload']
    obj = p.get('item') or {}
    return (record['type'] == 'event_msg'
            and p.get('type') in ('item_started', 'item_completed')
            and bool(p.get('turn_id')) and bool(obj.get('id'))
            and (obj.get('type') in (
                'McpToolCall', 'CommandExecution', 'FileChange', 'DynamicToolCall',
                'CollabAgentToolCall', 'WebSearch', 'ImageView', 'ImageGeneration',
                'Reasoning', 'Plan') or
                (obj.get('type') == 'Extension' and obj.get('kind') == 'image_gen.generation')))


def message_index(db, thread):
    return tuple(db.execute(
        "select turn_id,item_id,item_type,rollout_ordinal from thread_items "
        "where thread_id=? and item_type in ('userMessage','agentMessage') "
        "order by rollout_ordinal,turn_id,item_id", (thread,)))


class History:
    def __init__(self, records, db, thread, ids):
        self.records = records
        self.thread = thread
        self.ids = set(ids)
        self.messages = message_index(db, thread)
        self.by_turn = defaultdict(dict)
        self.events = defaultdict(list)
        self.replies = defaultdict(list)
        self.aliases = defaultdict(list)
        self.canonical = set()
        self.index_aliases = None
        self.starts = defaultdict(list)
        self.ends = defaultdict(list)
        self.owners = []
        self.calls = defaultdict(list)
        self.last_barrier = -1
        self.ordinals = {}
        for tid, key, kind, ordinal in self.messages:
            require(key and key not in self.by_turn[tid], '消息索引重复，未修改')
            self.by_turn[tid][key] = kind
            self.ordinals[tid, key] = ordinal
            self.canonical.add(key)
        for j, r in enumerate(records):
            p = r['payload']
            typ = p.get('type')
            tid = owner(r)
            self.owners.append(tid)
            if r['type'] == 'compacted' or typ in ('thread_rolled_back','context_compacted','compaction'):
                self.last_barrier = j
            if r['type'] == 'response_item':
                if typ == 'message' and p.get('role') == 'assistant' and p.get('id'):
                    self.replies[p['id']].append(j)
                if p.get('call_id'):
                    self.calls[p['call_id']].append(j)
            if r['type'] != 'event_msg':
                continue
            if typ == 'task_started':
                self.starts[tid].append(j)
            elif typ in ('task_complete', 'turn_aborted'):
                self.ends[tid].append(j)
            elif typ == 'item_completed':
                obj = p.get('item') or {}
                key = obj.get('id')
                if key:
                    self.canonical.add(key)
                    self.events[tid, key].append(j)
                if obj.get('client_id') and obj['client_id'] != key:
                    self.aliases[obj['client_id']].append((tid, obj))

    def resolve(self, db, tid, user, key, refs):
        """A client id is usable only if both stores link it to one user message."""
        import json
        if self.index_aliases is None and (key in self.aliases or refs):
            self.index_aliases = defaultdict(list)
            if any(row[1] == 'item_json' for row in db.execute('pragma table_info(thread_items)')):
                for t, k, data in db.execute(
                    "select turn_id,item_id,item_json from thread_items "
                    "where thread_id=? and item_type='userMessage'", (self.thread,)):
                    obj = json.loads(data)
                    alias = obj.get('clientId')
                    if alias:
                        self.index_aliases[alias].append((t, k, obj))
                # Aliases may not shadow tool ids, including those outside this turn.
                self.canonical.update(row[0] for row in db.execute(
                    "select item_id from thread_items where thread_id=?", (self.thread,)))

        def canonical(ref):
            if ref not in self.aliases:
                return ref
            entries = self.aliases[ref]
            index = self.index_aliases[ref]
            err = '发送编号与本地消息不一致，整批未删'
            require(user and len(entries) == len(index) == 1 and ref not in self.canonical, err)
            t, raw = entries[0]
            u, k, stored = index[0]
            require(t == u == tid and k == raw.get('id') == stored.get('id')
                    and k not in self.aliases and raw.get('type') == 'UserMessage'
                    and stored.get('type') == 'userMessage'
                    and raw.get('content') and raw['content'] == stored.get('content'), err)
            return k

        require(isinstance(refs, list) and len(refs) <= 8 and
                all(isinstance(v, str) and v for v in refs), '消息编号格式错误')
        result = canonical(key)
        for ref in refs:
            if ref in self.canonical or ref in self.aliases:
                require(canonical(ref) == result, '同一行有冲突的消息编号，未修改')
        return result

    def reply(self, tid, key):
        # A late message can be separated from its model record by unrelated work.
        candidates = [k for k in self.replies[key] if self.owners[k] in (None, tid)]
        require(len(candidates) == 1, '无法唯一匹配助手回复，未修改')
        return candidates[0]

    def clear_turns(self, empty, removed, match):
        """Resolve the union once. Explicit ownership outranks physical position."""
        if not empty:
            return
        records = self.records
        for tid in empty:
            require(len(self.starts[tid]) == len(self.ends[tid]) == 1, '无法确认整轮起止，未修改')
            start, end = self.starts[tid][0], self.ends[tid][0]
            require(start < end, '轮次顺序异常，未修改')


        # Bind model records without a turn_id before considering physical ranges.
        # Preserve both halves of a foreign message, even if one sits outside.
        owners = self.owners.copy()
        for call_id, positions in self.calls.items():
            known = {owners[k] for k in positions if owners[k]}
            if known & empty:
                require(len(known) == 1, '工具记录归属冲突，未修改')
            if len(known) == 1:
                for k in positions:
                    owners[k] = next(iter(known))

        physical = [None] * len(records)
        active = {}
        for k, r in enumerate(records):
            p = r['payload']
            typ = p.get('type')
            tid = owners[k]
            if r['type'] == 'event_msg' and typ == 'task_started':
                active[tid] = k
            if active:
                physical[k] = next(reversed(active))
            if r['type'] == 'event_msg' and typ in ('task_complete','turn_aborted'):
                active.pop(tid, None)

        for (tid, key), positions in self.events.items():
            if tid in empty:
                continue
            for k in positions:
                obj = records[k]['payload']['item']
                if obj.get('type') not in ('UserMessage','AgentMessage'):
                    continue
                user = obj['type'] == 'UserMessage'
                nearby = (physical[k] in empty or
                          any(physical[j] in empty for j in self.replies.get(key, ())))
                if not nearby and user and k:
                    nearby = physical[k-1] in empty
                if not nearby or obj.get('questions'):
                    continue
                require(self.by_turn[tid].get(key) == ('userMessage' if user else 'agentMessage'),
                        '穿插的消息编号无法核实，未修改')
                pair, _ = match(records, k, obj, user, key, self)
                require(owners[pair] in (None, tid), '穿插的消息归属不一致')
                owners[pair] = tid

        for k, r in enumerate(records):
            if k in removed:
                continue
            p = r['payload']
            tid = owners[k]
            zone = physical[k]
            if zone in empty and tid and tid not in self.ids:
                raise ValueError('交错记录归属无法核实，未修改')
            actual = tid or zone
            if actual not in empty:
                continue
            if r['type'] == 'response_item' and (p.get('role') in ('system','developer')
                                                  or p.get('type') == 'additional_tools'):
                continue
            if r['type'] == 'event_msg' and p.get('type') == 'item_completed':
                obj = p.get('item') or {}
                require(obj.get('type') not in ('UserMessage','AgentMessage'),
                        '本轮还有未选中的消息，未修改')
            if r['type'] == 'response_item' and p.get('role') == 'assistant':
                require(p.get('type') != 'message', '未核实的助手正文，整批未删')
            if zone != actual:
                require(background_event(r) or r['type'] in ('token_usage_record','turn_context')
                        or (r['type'] == 'event_msg' and p.get('type') in
                            ('task_started','task_complete','turn_aborted','token_count'))
                        or (r['type'] == 'response_item' and p.get('type') in
                            ('function_call','function_call_output','custom_tool_call',
                             'custom_tool_call_output','reasoning')), '交错记录归属无法核实，未修改')
            removed.add(k)
