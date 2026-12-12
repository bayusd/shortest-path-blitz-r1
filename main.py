import os


def main():
    indir = os.environ.get('MAKEFUN_INPUT_DIR', '/input')
    outdir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    names = os.listdir(indir)
    name = names[0]
    data = open(indir + '/' + name, 'rb').read()
    nums = None
    if len(data) > 30000:
        try:
            import _json

            class Ctx:
                pass

            ctx = Ctx()
            ctx.object_hook = None
            ctx.object_pairs_hook = None
            ctx.parse_int = int
            ctx.parse_float = float
            ctx.parse_constant = lambda x: x
            ctx.strict = True
            ctx.memo = {}
            s = data.translate(bytes.maketrans(b' \n', b',,')).decode()
            if s[-1:] == ',':
                s = s[:-1]
            nums = _json.make_scanner(ctx)('[' + s + ']', 0)[0]
        except Exception:
            nums = None
    if nums is None:
        nums = list(map(int, data.split()))
    N = nums[0]
    M = nums[1]
    Q = nums[2]
    end = 3 + 3 * M
    oid = name[:-3] if name.endswith('.in') else name

    if M == 0:
        ans = ['0' if s == t else '-1'
               for s, t in zip(nums[end::2], nums[end + 1::2])]
        with open(outdir + '/' + oid + '.out', 'w') as f:
            f.write('\n'.join(ans))
        os._exit(0)

    adj = [[] for _ in range(N)]
    indeg = [0] * N
    maxw = 0
    it = iter(nums[3:end])
    for u in it:
        v = next(it)
        w = next(it)
        if u != v:
            adj[u].append((w << 15) | v)
            indeg[v] += 1
            if w > maxw:
                maxw = w

    ts = nums[end + 1::2]
    groups = {}
    for qi, src in enumerate(nums[end::2]):
        g = groups.get(src)
        if g is None:
            groups[src] = [qi]
        else:
            g.append(qi)

    # Chain compression: contract maximal paths of indeg==1/outdeg==1 nodes.
    internal = bytearray(1 if (indeg[u] == 1 and len(adj[u]) == 1) else 0
                         for u in range(N))
    n_internal = sum(internal)
    chain_of = [-1] * N
    prefix = [0] * N
    chains = []
    cadj = adj
    cmaxw = maxw
    if n_internal >= 1200 and n_internal * 6 >= N and n_internal * len(groups) >= 9000:
        cadj = [None] * N
        cmaxw = 0
        ok = True
        for u in range(N):
            if internal[u]:
                cadj[u] = []
                continue
            a = adj[u]
            na = None
            for i, e in enumerate(a):
                v = e & 32767
                w = e >> 15
                if not internal[v]:
                    if w > cmaxw:
                        cmaxw = w
                    if na is not None:
                        na.append(e)
                    continue
                if na is None:
                    na = a[:i]
                ci = len(chains)
                p = w
                cur = v
                steps = 0
                while internal[cur]:
                    chain_of[cur] = ci
                    prefix[cur] = p
                    e2 = adj[cur][0]
                    p += e2 >> 15
                    cur = e2 & 32767
                    steps += 1
                    if steps > N:
                        ok = False
                        break
                if not ok:
                    break
                chains.append((u, cur, p))
                if cur != u:
                    na.append((p << 15) | cur)
                    if p > cmaxw:
                        cmaxw = p
            cadj[u] = a if na is None else na
            if not ok:
                break
        if ok:
            for u in range(N):
                if internal[u] and chain_of[u] < 0:
                    internal[u] = 0
                    cadj[u] = adj[u]
                    w = adj[u][0] >> 15
                    if w > cmaxw:
                        cmaxw = w
        else:
            cadj = adj
            cmaxw = maxw
            internal = bytearray(N)
            chain_of = [-1] * N
            chains = []
    else:
        internal = bytearray(N)

    cn_of = list(range(N))
    add_of = [0] * N
    if chains:
        for t in range(N):
            if internal[t]:
                cn_of[t] = chains[chain_of[t]][0]
                add_of[t] = prefix[t]

    ans = [None] * Q
    INF = 1 << 62
    dist = [INF] * N
    tmark = [0] * N
    tseen = [0] * N
    stamp = 0

    if cmaxw <= 1024:
        from heapq import heappush, heappop, heapify
        hp = heappush
        hpop = heappop
        B = 1
        while B <= cmaxw:
            B <<= 1
        mask = B - 1
        buckets = [[] for _ in range(B)]
        for src, qlist in groups.items():
            stamp += 1
            if internal[src]:
                src_ci = chain_of[src]
                seed_node = chains[src_ci][1]
                seed_d = chains[src_ci][2] - prefix[src]
                src_p = prefix[src]
            else:
                src_ci = -1
                seed_node = src
                seed_d = 0
                src_p = 0
            uniq = []
            remaining = 0
            if chains:
                pend = []
                for qi in qlist:
                    t = ts[qi]
                    if src_ci >= 0 and chain_of[t] == src_ci and prefix[t] >= src_p:
                        ans[qi] = str(prefix[t] - src_p)
                    else:
                        pend.append(qi)
                        if tseen[t] != stamp:
                            tseen[t] = stamp
                            uniq.append(t)
                            cn = cn_of[t]
                            if tmark[cn] != stamp:
                                tmark[cn] = stamp
                                remaining += 1
            else:
                pend = qlist
                for qi in qlist:
                    t = ts[qi]
                    if tseen[t] != stamp:
                        tseen[t] = stamp
                        uniq.append(t)
                        tmark[t] = stamp
                        remaining += 1
            dist[seed_node] = seed_d
            touched = [seed_node]
            limit = seed_d + 200000
            cur = seed_d
            b0 = seed_d & mask
            buckets[b0].append(seed_node)
            used = [b0]
            pending_n = 1
            switched = False
            while pending_n:
                b = buckets[cur & mask]
                while not b:
                    cur += 1
                    if cur > limit:
                        break
                    b = buckets[cur & mask]
                if cur > limit:
                    switched = True
                    break
                u = b.pop()
                pending_n -= 1
                if dist[u] != cur:
                    continue
                if tmark[u] == stamp:
                    tmark[u] = 0
                    remaining -= 1
                    if remaining == 0:
                        break
                for e in cadj[u]:
                    v = e & 32767
                    nd = cur + (e >> 15)
                    if nd < dist[v]:
                        touched.append(v)
                        dist[v] = nd
                        bi = nd & mask
                        bb = buckets[bi]
                        if not bb:
                            used.append(bi)
                        bb.append(v)
                        pending_n += 1
            for idx in used:
                del buckets[idx][:]
            if switched and remaining:
                heap = [(dist[v] << 15) | v for v in touched]
                heapify(heap)
                while heap:
                    key = hpop(heap)
                    d = key >> 15
                    u = key & 32767
                    if dist[u] != d:
                        continue
                    if tmark[u] == stamp:
                        tmark[u] = 0
                        remaining -= 1
                        if remaining == 0:
                            break
                    for e in cadj[u]:
                        v = e & 32767
                        nd = d + (e >> 15)
                        if nd < dist[v]:
                            touched.append(v)
                            dist[v] = nd
                            hp(heap, (nd << 15) | v)
            if len(uniq) == len(pend):
                for qi, t in zip(pend, uniq):
                    dv = dist[cn_of[t]]
                    ans[qi] = '-1' if dv == INF else str(dv + add_of[t])
            elif len(uniq) * 2 < len(pend):
                tans = {}
                for t in uniq:
                    dv = dist[cn_of[t]]
                    tans[t] = '-1' if dv == INF else str(dv + add_of[t])
                for qi in pend:
                    ans[qi] = tans[ts[qi]]
            else:
                for qi in pend:
                    t = ts[qi]
                    dv = dist[cn_of[t]]
                    ans[qi] = '-1' if dv == INF else str(dv + add_of[t])
            for v in touched:
                dist[v] = INF
    else:
        from heapq import heappush, heappop
        hp = heappush
        hpop = heappop
        for src, qlist in groups.items():
            stamp += 1
            if internal[src]:
                src_ci = chain_of[src]
                seed_node = chains[src_ci][1]
                seed_d = chains[src_ci][2] - prefix[src]
                src_p = prefix[src]
            else:
                src_ci = -1
                seed_node = src
                seed_d = 0
                src_p = 0
            uniq = []
            remaining = 0
            if chains:
                pend = []
                for qi in qlist:
                    t = ts[qi]
                    if src_ci >= 0 and chain_of[t] == src_ci and prefix[t] >= src_p:
                        ans[qi] = str(prefix[t] - src_p)
                    else:
                        pend.append(qi)
                        if tseen[t] != stamp:
                            tseen[t] = stamp
                            uniq.append(t)
                            cn = cn_of[t]
                            if tmark[cn] != stamp:
                                tmark[cn] = stamp
                                remaining += 1
            else:
                pend = qlist
                for qi in qlist:
                    t = ts[qi]
                    if tseen[t] != stamp:
                        tseen[t] = stamp
                        uniq.append(t)
                        tmark[t] = stamp
                        remaining += 1
            dist[seed_node] = seed_d
            touched = [seed_node]
            heap = [(seed_d << 15) | seed_node]
            while heap:
                key = hpop(heap)
                d = key >> 15
                u = key & 32767
                if dist[u] != d:
                    continue
                if tmark[u] == stamp:
                    tmark[u] = 0
                    remaining -= 1
                    if remaining == 0:
                        break
                for e in cadj[u]:
                    v = e & 32767
                    nd = d + (e >> 15)
                    if nd < dist[v]:
                        touched.append(v)
                        dist[v] = nd
                        hp(heap, (nd << 15) | v)
            if len(uniq) == len(pend):
                for qi, t in zip(pend, uniq):
                    dv = dist[cn_of[t]]
                    ans[qi] = '-1' if dv == INF else str(dv + add_of[t])
            elif len(uniq) * 2 < len(pend):
                tans = {}
                for t in uniq:
                    dv = dist[cn_of[t]]
                    tans[t] = '-1' if dv == INF else str(dv + add_of[t])
                for qi in pend:
                    ans[qi] = tans[ts[qi]]
            else:
                for qi in pend:
                    t = ts[qi]
                    dv = dist[cn_of[t]]
                    ans[qi] = '-1' if dv == INF else str(dv + add_of[t])
            for v in touched:
                dist[v] = INF

    with open(outdir + '/' + oid + '.out', 'w') as f:
        f.write('\n'.join(ans))
    os._exit(0)


main()
