import bpy, math
import numpy as np
from mathutils import Vector, Matrix

sc = bpy.context.scene
BEND = 0.0


def rng(s):
    return np.random.default_rng(s)


def nrm(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)


def coll(name, hide=False):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
        sc.collection.children.link(c)
        c.hide_render = hide
    return c


# ---------------------------------------------------------------- mesh
def make_mesh(
    name,
    V,
    Q=None,
    T=None,
    mats=(),
    mq=None,
    mt=None,
    attrs=None,
    smooth=True,
    col="scene",
    hide=False,
):
    V = np.array(V, np.float32)
    if BEND and col == "scene":
        y = np.clip(V[:, 1], 0, None)
        V[:, 0] += np.where(y < 130, BEND * y * y, BEND * (130 * 130 + 260 * (y - 130)))
    Q = np.zeros((0, 4), np.int32) if Q is None or len(Q) == 0 else np.asarray(Q, np.int32)
    T = np.zeros((0, 3), np.int32) if T is None or len(T) == 0 else np.asarray(T, np.int32)
    me = bpy.data.meshes.new(name)
    nq, nt = len(Q), len(T)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.ravel())
    if nq + nt:
        loops = np.concatenate([Q.ravel(), T.ravel()]).astype(np.int32)
        st = np.concatenate([np.arange(nq) * 4, nq * 4 + np.arange(nt) * 3]).astype(np.int32)
        me.loops.add(len(loops))
        me.loops.foreach_set("vertex_index", loops)
        me.polygons.add(nq + nt)
        me.polygons.foreach_set("loop_start", st)
        mi = np.concatenate(
            [
                np.zeros(nq, np.int32) if mq is None else mq,
                np.zeros(nt, np.int32) if mt is None else mt,
            ]
        ).astype(np.int32)
        me.update(calc_edges=True)
        me.polygons.foreach_set("material_index", mi)
        me.polygons.foreach_set(
            "use_smooth",
            (
                np.full(nq + nt, smooth, dtype=bool)
                if np.isscalar(smooth)
                else np.asarray(smooth, dtype=bool)
            ),
        )
    for m in mats:
        me.materials.append(m)
    for k, a in (attrs or {}).items():
        a = np.asarray(a, np.float32)
        if a.ndim == 1:
            at = me.attributes.new(k, "FLOAT", "POINT")
            at.data.foreach_set("value", a)
        else:
            at = me.attributes.new(k, "FLOAT_VECTOR", "POINT")
            at.data.foreach_set("vector", a.ravel())
    me.update()
    ob = bpy.data.objects.new(name, me)
    coll(col, hide).objects.link(ob)
    ob.cycles.use_deform_motion = False if hasattr(ob.cycles, "use_deform_motion") else None
    return ob


# bevelled box template
def _box_t():
    K = np.array([[(-1, 1)[(k >> a) & 1] for a in range(3)] for k in range(8)], float)
    sg = np.repeat(K, 3, 0)
    full = np.tile(np.eye(3), (8, 1))  # full[i,a]=1 -> full extent
    pos = sg * (full + (1 - full) * 0.8)
    q = []
    t = []
    idx = lambda k, a: 3 * k + a
    for a in range(3):
        b, c = [x for x in range(3) if x != a]
        for s in (0, 1):
            ks = [k for k in range(8) if ((k >> a) & 1) == s]
            ks = sorted(ks, key=lambda k: math.atan2(K[k][c], K[k][b]))
            q.append([idx(k, a) for k in ks])
        for k in range(8):
            if not (k >> a) & 1:
                k2 = k | (1 << a)
                q.append([idx(k, b), idx(k2, b), idx(k2, c), idx(k, c)])
    for k in range(8):
        t.append([idx(k, 0), idx(k, 1), idx(k, 2)])

    def fix(f):
        p = pos[f]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        return f if n @ p.mean(0) > 0 else f[::-1]

    return sg, full, np.array([fix(f) for f in q]), np.array([fix(f) for f in t])


_BS, _BF, _BQ, _BT = _box_t()


class MB:
    def __init__(s):
        s.V = []
        s.Q = []
        s.T = []
        s.mq = []
        s.mt = []
        s.at = []
        s.n = 0

    def add(s, V, Q=None, T=None, m=0, sm=True, **at):
        V = np.asarray(V, float).reshape(-1, 3)
        if not hasattr(s, "sq"):
            s.sq = []
            s.st = []
        if Q is not None and len(Q):
            Q = np.asarray(Q).reshape(-1, 4)
            s.Q.append(Q + s.n)
            s.mq.append(np.full(len(Q), m))
            s.sq.append(np.full(len(Q), sm))
        if T is not None and len(T):
            T = np.asarray(T).reshape(-1, 3)
            s.T.append(T + s.n)
            s.mt.append(np.full(len(T), m))
            s.st.append(np.full(len(T), sm))
        s.V.append(V)
        s.at.append((len(V), at))
        s.n += len(V)

    def boxes(s, C, S, b=0.01, m=0, rot=None, M=None, **at):
        """C centers (n,3) ; S full sizes ; rot z angle(n) or M (n,3,3)"""
        C = np.atleast_2d(np.asarray(C, float))
        n = len(C)
        S = np.broadcast_to(np.asarray(S, float), (n, 3))
        H = S / 2
        b = np.minimum(np.broadcast_to(np.asarray(b, float), (n,)), H.min(1) * 0.49)
        L = _BS[None] * (H[:, None] - b[:, None, None] * (1 - _BF)[None])
        lc = L.reshape(-1, 3).copy()
        if rot is not None:
            r = np.broadcast_to(rot, (n,))
            c, si = np.cos(r), np.sin(r)
            z = np.zeros(n)
            o = np.ones(n)
            M = np.stack(
                [np.stack([c, -si, z], -1), np.stack([si, c, z], -1), np.stack([z, z, o], -1)], 1
            )
        if M is not None:
            L = np.einsum("nij,nkj->nki", np.broadcast_to(M, (n, 3, 3)), L)
        V = (L + C[:, None]).reshape(-1, 3)
        o = np.arange(n)[:, None, None] * 24
        at = {
            k: np.repeat(np.broadcast_to(np.asarray(v, float), (n,) + np.shape(v)[1:]), 24, 0)
            for k, v in at.items()
        }
        s.add(
            V, (_BQ[None] + o).reshape(-1, 4), (_BT[None] + o).reshape(-1, 3), m, False, lc=lc, **at
        )

    def box(s, x0, x1, y0, y1, z0, z1, b=0.01, m=0, **at):
        if abs(y1 - y0) > 5:
            k = int(abs(y1 - y0) / 2.0) + 1
            e = np.linspace(min(y0, y1), max(y0, y1), k + 1)
            for i in range(k):
                s.box(x0, x1, e[i], e[i + 1] + 0.01, z0, z1, 0.0, m, **at)
            return
        s.boxes(
            [[(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2]],
            [[abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)]],
            b,
            m,
            **{k: [v] for k, v in at.items()}
        )

    def grid(s, P, m=0, closeu=False, closev=False, flip=False, sm=True, **at):
        """P (n,k,3) lofted grid"""
        P = np.asarray(P, float)
        n, k = P.shape[:2]
        I = np.arange(n * k).reshape(n, k)
        if closeu:
            I = np.vstack([I, I[:1]])
        if closev:
            I = np.hstack([I, I[:, :1]])
        q = np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]], -1).reshape(-1, 4)
        s.add(P.reshape(-1, 3), q[:, ::-1] if flip else q, m=m, sm=sm, **at)

    def tubes(s, P, R, k=6, m=0, cap=False, **at):
        """P (m,n,3) polylines, R (m,n) radii. at values (m,n) or (m,)"""
        P = np.asarray(P, float)
        R = np.asarray(R, float)
        if P.ndim == 2:
            P = P[None]
        M, n = P.shape[:2]
        R = np.broadcast_to(np.asarray(R, float), (M, n)) if np.ndim(R) < 2 else R
        Tn = nrm(np.gradient(P, axis=1))
        a = np.where(np.abs(Tn[:, 0, 2:3]) < 0.9, [[0, 0, 1.0]], [[1.0, 0, 0]])
        u = nrm(np.cross(a, Tn[:, 0]))
        U = np.zeros_like(P)
        for i in range(n):
            u = nrm(u - Tn[:, i] * np.sum(u * Tn[:, i], -1, keepdims=True))
            U[:, i] = u
        W = np.cross(Tn, U)
        th = np.arange(k) / k * 2 * np.pi
        V = P[:, :, None] + R[:, :, None, None] * (
            np.cos(th)[None, None, :, None] * U[:, :, None]
            + np.sin(th)[None, None, :, None] * W[:, :, None]
        )
        I = np.arange(M * n * k).reshape(M, n, k)
        J = np.roll(I, -1, 2)
        q = np.stack([I[:, :-1], J[:, :-1], J[:, 1:], I[:, 1:]], -1).reshape(-1, 4)
        A = {}
        for kk, v in at.items():
            v = np.asarray(v, float)
            if v.ndim == 1:
                v = np.repeat(v[:, None], n, 1)
            A[kk] = np.repeat(v.reshape(M * n, *v.shape[2:]), k, 0)
        s.add(V, q, m=m, **A)

    def ribbons(s, P, W, m=0, side=None, up=0.0, **at):
        """P (m,n,3); W (m,n) half widths; at values (m,)"""
        M, n = P.shape[:2]
        Tn = nrm(np.gradient(P, axis=1))
        sd = nrm(np.cross(Tn, np.array([0, 0, 1.0]))) if side is None else side
        V = np.stack([P - sd * W[..., None], P + sd * W[..., None]], 2)
        I = np.arange(M * n * 2).reshape(M, n, 2)
        q = np.stack([I[:, :-1, 0], I[:, :-1, 1], I[:, 1:, 1], I[:, 1:, 0]], -1).reshape(-1, 4)
        A = {}
        for kk, v in at.items():
            v = np.asarray(v, float)
            if v.ndim == 1:
                v = np.repeat(v[:, None], n, 1)
            A[kk] = np.repeat(v.reshape(M * n, *v.shape[2:]), 2, 0)
        s.add(V, q, m=m, **A)

    def obj(s, name, mats, smooth=True, col="scene", hide=False):
        V = np.concatenate(s.V)
        keys = set(k for _, a in s.at for k in a)
        attrs = {}
        for k in keys:
            sh = [np.shape(a[k])[1:] for _, a in s.at if k in a][0]
            attrs[k] = np.concatenate(
                [
                    np.asarray(a[k], float).reshape((n,) + sh) if k in a else np.zeros((n,) + sh)
                    for n, a in s.at
                ]
            )
        cat = lambda l: np.concatenate(l) if l else None
        if smooth is True:
            smooth = np.concatenate(s.sq + s.st)
        return make_mesh(
            name, V, cat(s.Q), cat(s.T), mats, cat(s.mq), cat(s.mt), attrs, smooth, col, hide
        )


# ---------------------------------------------------------------- geometry nodes
def _gn(name):
    g = bpy.data.node_groups.new(name, "GeometryNodeTree")
    g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    return g, g.nodes.new("NodeGroupInput"), g.nodes.new("NodeGroupOutput")


def _attr(g, name, t):
    n = g.nodes.new("GeometryNodeInputNamedAttribute")
    n.data_type = t
    n.inputs["Name"].default_value = name
    return n.outputs[0]


def scatter(name, src, P, rot, scl, col="scene"):
    P = np.asarray(P, float).reshape(-1, 3)
    n = len(P)
    if n == 0:
        return None
    rot = np.asarray(rot, float)
    rot = (
        np.stack([np.zeros(n), np.zeros(n), np.broadcast_to(rot, (n,))], -1)
        if rot.ndim < 2
        else rot
    )
    scl = np.asarray(scl, float)
    scl = np.repeat(np.broadcast_to(scl, (n,))[:, None], 3, 1) if scl.ndim < 2 else scl
    rot = np.array(rot)
    if BEND and col == "scene":
        rot[:, 2] -= np.arctan(2 * BEND * np.clip(P[:, 1], 0, 130))
    ob = make_mesh(name, P, attrs={"rot": rot, "scl": scl}, col=col)
    g, gi, go = _gn("sc_" + name)
    ip = g.nodes.new("GeometryNodeInstanceOnPoints")
    oi = g.nodes.new("GeometryNodeObjectInfo")
    oi.inputs["Object"].default_value = src
    oi.inputs["As Instance"].default_value = True
    l = g.links.new
    l(gi.outputs[0], ip.inputs["Points"])
    l(oi.outputs["Geometry"], ip.inputs["Instance"])
    l(_attr(g, "rot", "FLOAT_VECTOR"), ip.inputs["Rotation"])
    l(_attr(g, "scl", "FLOAT_VECTOR"), ip.inputs["Scale"])
    l(ip.outputs[0], go.inputs[0])
    ob.modifiers.new("s", "NODES").node_group = g
    return ob


def wind(ob, amp=0.05, freq=0.7, spd=0.8, amp2=0.012, freq2=5.0, spd2=2.2):
    """position offset by two 4D noise octaves x attribute 'wnd'"""
    g, gi, go = _gn("wind_" + ob.name)
    l = g.links.new
    N = g.nodes.new
    t = N("GeometryNodeInputSceneTime").outputs["Seconds"]
    pos = N("GeometryNodeInputPosition").outputs[0]
    tot = None
    for a, f, sp in ((amp, freq, spd), (amp2, freq2, spd2)):
        nz = N("ShaderNodeTexNoise")
        nz.noise_dimensions = "4D"
        nz.inputs["Scale"].default_value = f
        nz.inputs["Detail"].default_value = 1
        l(pos, nz.inputs["Vector"])
        mt = N("ShaderNodeMath")
        mt.operation = "MULTIPLY"
        mt.inputs[1].default_value = sp
        l(t, mt.inputs[0])
        l(mt.outputs[0], nz.inputs["W"])
        sb = N("ShaderNodeVectorMath")
        sb.operation = "SUBTRACT"
        l(nz.outputs["Color"], sb.inputs[0])
        sb.inputs[1].default_value = (0.5, 0.5, 0.5)
        sl = N("ShaderNodeVectorMath")
        sl.operation = "SCALE"
        l(sb.outputs[0], sl.inputs[0])
        sl.inputs["Scale"].default_value = a * 2
        if tot is None:
            tot = sl.outputs[0]
        else:
            ad = N("ShaderNodeVectorMath")
            l(tot, ad.inputs[0])
            l(sl.outputs[0], ad.inputs[1])
            tot = ad.outputs[0]
    sl = N("ShaderNodeVectorMath")
    sl.operation = "SCALE"
    l(tot, sl.inputs[0])
    l(_attr(g, "wnd", "FLOAT"), sl.inputs["Scale"])
    sp = N("GeometryNodeSetPosition")
    l(gi.outputs[0], sp.inputs["Geometry"])
    l(sl.outputs[0], sp.inputs["Offset"])
    l(sp.outputs[0], go.inputs[0])
    ob.modifiers.new("wind", "NODES").node_group = g


# ---------------------------------------------------------------- shader DSL
class Sh:
    def __init__(s, name, world=None):
        if world:
            s.m = world
        else:
            s.m = bpy.data.materials.new(name)
        s.m.use_nodes = True
        s.t = s.m.node_tree
        s.t.nodes.clear()
        s.out = s.t.nodes.new("ShaderNodeOutputWorld" if world else "ShaderNodeOutputMaterial")

    def set(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            s.t.links.new(v, sock)
        elif isinstance(v, (tuple, list)):
            v = tuple(v)
            L = len(sock.default_value)
            sock.default_value = (v + (1.0,))[:L] if L > len(v) else v[:L]
        else:
            try:
                sock.default_value = v
            except Exception:
                sock.default_value = (
                    (v,) * len(sock.default_value) if len(sock.default_value) < 4 else (v, v, v, 1)
                )

    def n(s, kind, props=None, out=0, **inp):
        nd = s.t.nodes.new("ShaderNode" + kind)
        for k, v in (props or {}).items():
            setattr(nd, k, v)
        for k, v in inp.items():
            if v is None:
                continue
            s.set(nd.inputs[int(k[1:])] if k[0] == "_" else nd.inputs[k.replace("_", " ")], v)
        return nd if out is None else nd.outputs[out]

    def M(s, op, a, b=None, c=None, clamp=False):
        return s.n("Math", {"operation": op, "use_clamp": clamp}, _0=a, _1=b, _2=c)

    def V(s, op, a, b=None, sc=None, out=0):
        nd = s.n("VectorMath", {"operation": op}, None, _0=a, _1=b)
        if sc is not None:
            s.set(nd.inputs["Scale"], sc)
        return nd.outputs[out]

    def mix(s, f, a, b, bl="MIX"):
        return s.n("Mix", {"data_type": "RGBA", "blend_type": bl}, 2, _0=f, _6=a, _7=b)

    def mixf(s, f, a, b):
        return s.n("Mix", {"data_type": "FLOAT"}, 0, _0=f, _2=a, _3=b)

    def ramp(s, f, st, interp="LINEAR"):
        nd = s.n("ValToRGB", None, None, _0=f)
        cr = nd.color_ramp
        cr.interpolation = interp
        while len(cr.elements) < len(st):
            cr.elements.new(0.5)
        for e, (p, c) in zip(cr.elements, st):
            e.position = p
            e.color = (c, c, c, 1) if not isinstance(c, (tuple, list)) else tuple(c) + (1,)
        return nd.outputs[0]

    def mr(s, v, a, b, c=0.0, d=1.0, smooth=False):
        return s.n(
            "MapRange",
            {"interpolation_type": "SMOOTHSTEP" if smooth else "LINEAR"},
            0,
            _0=v,
            _1=a,
            _2=b,
            _3=c,
            _4=d,
        )

    def noise(s, v, sc, det=4, rough=0.55, out=0, dist=0.0, w=None):
        p = {"noise_dimensions": "4D"} if w is not None else None
        return s.n(
            "TexNoise",
            p,
            out,
            Vector=v,
            Scale=sc,
            Detail=det,
            Roughness=rough,
            Distortion=dist,
            W=w,
        )

    def voro(s, v, sc, feat="F1", out=0):
        return s.n("TexVoronoi", {"feature": feat}, out, Vector=v, Scale=sc)

    def mapv(s, v, sc=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0)):
        return s.n("Mapping", None, 0, Vector=v, Scale=sc, Location=loc, Rotation=rot)

    def attr(s, name, out="Vector"):
        return s.n("Attribute", {"attribute_name": name}, out)

    def pos(s):
        return s.n("NewGeometry", None, "Position")

    def obj(s):
        return s.n("TexCoord", None, "Object")

    def xyz(s, v):
        nd = s.n("SeparateXYZ", None, None, _0=v)
        return nd.outputs

    def rnd(s):
        return s.n("ObjectInfo", None, "Random")

    def bump(s, h, st=0.3, d=0.01, n=None):
        return s.n("Bump", None, 0, Height=h, Strength=st, Distance=d, Normal=n)

    def pbr(s, col, rough=0.5, bump=None, **kw):
        return s.n("BsdfPrincipled", None, 0, Base_Color=col, Roughness=rough, Normal=bump, **kw)

    def add(s, a, b):
        return s.n("AddShader", None, 0, _0=a, _1=b)

    def mixs(s, f, a, b):
        return s.n("MixShader", None, 0, _0=f, _1=a, _2=b)

    def hsv(s, c, h=0.5, sa=1.0, v=1.0):
        return s.n("HueSaturation", None, 0, Color=c, Hue=h, Saturation=sa, Value=v)

    def done(s, sh):
        s.t.links.new(sh, s.out.inputs[0])
        return s.m
