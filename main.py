import os
from heapq import heappush, heappop


def main():
    indir = os.environ.get('MAKEFUN_INPUT_DIR', '/input')
    outdir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    names = os.listdir(indir)
    name = names[0]
    data = open(indir + '/' + name, 'rb').read()
    nums = None
    if len(data) > 200000:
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

    adj = [[] for _ in range(N)]
    indeg = [0] * N
    maxw = 0
    for u, v, w in zip(nums[3:end:3], nums[4:end:3], nums[5:end:3]):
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
    internal = bytearray(N)
    n_internal = 0
    for u in range(N):
        if indeg[u] == 1 and len(adj[u]) == 1:
            internal[u] = 1
            n_internal += 1
    chain_of = [-1] * N
    prefix = [0] * N
    chains = []
    cadj = adj
    cmaxw = maxw
    if n_internal >= 2000 and n_internal * len(groups) >= 40000:
        cadj = [None] * N
        cmaxw = 0
        ok = True
        for u in range(N):
            if internal[u]:
                cadj[u] = []
                continue
            a = adj[u]
            has = False
            for e in a:
                if internal[e & 32767]:
                    has = True
                    break
            if not has:
                cadj[u] = a
                for e in a:
                    w = e >> 15
                    if w > cmaxw:
                        cmaxw = w
                continue
            na = []
            for e in a:
                v = e & 32767
                w = e >> 15
                if not internal[v]:
                    na.append(e)
                    if w > cmaxw:
                        cmaxw = w
                else:
                    nodes = []
                    p = w
                    cur = v
                    steps = 0
                    while internal[cur]:
                        nodes.append((cur, p))
                        e2 = adj[cur][0]
                        p += e2 >> 15
                        cur = e2 & 32767
                        steps += 1
                        if steps > N:
                            ok = False
                            break
                    if not ok:
                        break
                    ci = len(chains)
                    chains.append((u, cur, p))
                    for node, pp in nodes:
                        chain_of[node] = ci
                        prefix[node] = pp
                    if cur != u:
                        na.append((p << 15) | cur)
                        if p > cmaxw:
                            cmaxw = p
            cadj[u] = na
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

    ans = [0] * Q
    INF = 1 << 62
    dist = [INF] * N
    tmark = [0] * N
    stamp = 0
    hp = heappush
    hpop = heappop

    if cmaxw <= 1024:
        B = cmaxw + 1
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
            remaining = 0
            pending = []
            for qi in qlist:
                t = ts[qi]
                if src_ci >= 0 and chain_of[t] == src_ci and prefix[t] >= src_p:
                    ans[qi] = prefix[t] - src_p
                else:
                    pending.append(qi)
                    cn = chains[chain_of[t]][0] if internal[t] else t
                    if tmark[cn] != stamp:
                        tmark[cn] = stamp
                        remaining += 1
            dist[seed_node] = seed_d
            touched = [seed_node]
            limit = seed_d + 200000
            cur = seed_d
            b0 = seed_d % B
            buckets[b0].append(seed_node)
            used = [b0]
            pending_n = 1
            done = True
            while pending_n:
                b = buckets[cur % B]
                while not b:
                    cur += 1
                    if cur > limit:
                        break
                    b = buckets[cur % B]
                if cur > limit:
                    done = False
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
                        if dist[v] == INF:
                            touched.append(v)
                        dist[v] = nd
                        bi = nd % B
                        bb = buckets[bi]
                        if not bb:
                            used.append(bi)
                        bb.append(v)
                        pending_n += 1
            for idx in used:
                del buckets[idx][:]
            if not done:
                for v in touched:
                    dist[v] = INF
                remaining = 0
                for qi in pending:
                    t = ts[qi]
                    cn = chains[chain_of[t]][0] if internal[t] else t
                    if tmark[cn] != stamp:
                        tmark[cn] = stamp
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
                            if dist[v] == INF:
                                touched.append(v)
                            dist[v] = nd
                            hp(heap, (nd << 15) | v)
            for qi in pending:
                t = ts[qi]
                if internal[t]:
                    dv = dist[chains[chain_of[t]][0]]
                    ans[qi] = dv + prefix[t] if dv != INF else -1
                else:
                    dv = dist[t]
                    ans[qi] = dv if dv != INF else -1
            for v in touched:
                dist[v] = INF
    else:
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
            remaining = 0
            pending = []
            for qi in qlist:
                t = ts[qi]
                if src_ci >= 0 and chain_of[t] == src_ci and prefix[t] >= src_p:
                    ans[qi] = prefix[t] - src_p
                else:
                    pending.append(qi)
                    cn = chains[chain_of[t]][0] if internal[t] else t
                    if tmark[cn] != stamp:
                        tmark[cn] = stamp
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
                        if dist[v] == INF:
                            touched.append(v)
                        dist[v] = nd
                        hp(heap, (nd << 15) | v)
            for qi in pending:
                t = ts[qi]
                if internal[t]:
                    dv = dist[chains[chain_of[t]][0]]
                    ans[qi] = dv + prefix[t] if dv != INF else -1
                else:
                    dv = dist[t]
                    ans[qi] = dv if dv != INF else -1
            for v in touched:
                dist[v] = INF

    oid = name[:-3] if name.endswith('.in') else name
    with open(outdir + '/' + oid + '.out', 'w') as f:
        f.write('\n'.join(map(str, ans)))
    os._exit(0)


main()
