"""Illustrative cuff-first cloth sweep. The timeline drives appearance, not yarn mechanics."""
import numpy as np
from pxr import Gf, UsdGeom, UsdShade, Sdf, Vt


# Metres of the display sock along its centreline, independent of the machine's actual gauge.
PARTS = ("cuff", "leg", "heel", "foot", "toe")
LENGTHS = np.array([.036, .114, .064, .112, .044])
N = 168
S = np.linspace(0, .370, 186)[:, None]
A = np.arange(N) * (2 * np.pi / N)
C, Y = np.cos(A), np.sin(A)


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def cloth(length):
    # Narrow the red pocket towards the instep, keeping both material boundaries continuous.
    width = smooth((C + .26) / 1.16)
    s = S + np.interp(S, [.088, .150, .182, .214, .276], [0, .030, 0, -.030, 0]) * (1 - width)
    cuff = 1 - smooth((s - .033) / .003)
    instep = 1 - smooth((s - .14) / .024) * smooth((C + .28) / .2)
    leg = (1 - cuff) * instep * (1 - smooth((s - .319) / .007))
    folds = .00125 * cuff * np.cos(42 * A) - .0021 * leg * ((1 - np.cos(14 * A)) / 2) ** 5
    knit = .00028 * np.cos(2 * np.pi * s / .0058 + 1.4 * np.cos(42 * A))
    radius = np.interp(s, [0, .003, .035, .044, .131, .182, .238, .313, .332],
                       [.034, .035, .034, .039, .034, .04, .033, .036, .035])
    toe = np.sqrt(np.maximum(0, 1 - np.clip((s - .326) / .044, 0, 1) ** 2))
    radius = (radius + folds + knit) * toe
    outside = radius * C + .010 * width * np.exp(-((s - .182) / .027) ** 2)
    y = radius * Y * (.88 - .1 * leg)
    # Bend the already knitted ankle only once it has cleared the machine.
    bend = smooth((length - .289) / .077)
    tilt = bend * 1.085 * (1 - smooth((s - .127) / .11))
    dx, dz = np.sin(tilt), np.cos(tilt)

    def backwards(speed):
        steps = (speed[:-1] + speed[1:]) * .5 * np.diff(s, axis=0)
        return np.vstack((-np.cumsum(steps[::-1], axis=0)[::-1], np.zeros(N)))

    x = backwards(dx) + dz * outside
    z = backwards(dz) + .370 - length - .004 - dx * outside
    # Show the live loops spanning the needle rim and drawing into the throat.
    # The final toe tapers as the operator takes the live stitches off the machine.
    edge_weight = smooth((z + .036) / .032) * (1 - smooth((length - .351) / .019))
    mouth = .051 + .012 * smooth((z + .012) / .008)
    x = x * (1-edge_weight) + mouth * C * edge_weight
    y = y * (1-edge_weight) + mouth * Y * edge_weight
    xyz = np.stack((x, y, z), axis=-1)
    tangent = np.roll(xyz, -1, axis=1) - np.roll(xyz, 1, axis=1)
    normals = np.cross(tangent, np.gradient(xyz, axis=0))
    normals /= np.maximum(1e-12, np.linalg.norm(normals, axis=2, keepdims=True))
    normals[-1] = [0, 0, 1]
    # Keep topology fixed. Unknitted rows coincide at the live edge.
    row = np.clip((s <= length).sum(axis=0) - 1, 0, len(S) - 2)
    col = np.arange(N)
    t = ((length - s[row, col]) / (s[row + 1, col] - s[row, col]))[:, None]
    edge = xyz[row, col] * (1 - t) + xyz[row + 1, col] * t
    xyz = np.where((s > length)[..., None], edge, xyz)
    normals = np.where((s > length)[..., None], normals[row, col], normals)
    return xyz.reshape(-1, 3), normals.reshape(-1, 3)


def panel(stage, name, faces, color):
    path = "/World/Fabric/" + name
    mesh = UsdGeom.Mesh.Define(stage, path)
    vertices, local = np.unique(faces.ravel(), return_inverse=True)
    mesh.CreateFaceVertexCountsAttr([4] * len(faces))
    mesh.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(local.astype(np.int32)))
    mesh.CreateSubdivisionSchemeAttr("none")
    mesh.CreateDoubleSidedAttr(True)
    mesh.SetNormalsInterpolation("vertex")
    mesh.CreateDisplayColorAttr([color])
    material = UsdShade.Material.Define(stage, path + "Wool")
    shader = UsdShade.Shader.Define(stage, path + "Wool/Surface")
    shader.CreateIdAttr("UsdPreviewSurface")
    shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(color)
    shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(.87)
    material.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")
    UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(material)
    return mesh, vertices


def build(stage, frames):
    """Author a Z-up metre-scale visualisation with one time code per input frame."""
    root = UsdGeom.Xform.Define(stage, "/World/Fabric")
    offset = root.AddTranslateOp()
    swing = root.AddRotateYOp()
    indices = np.arange(len(S) * N).reshape(-1, N)[:-1]
    right = np.roll(indices, -1, axis=1)
    faces = np.stack((indices, right, right + N, indices + N), axis=2)
    mid = (S[1:] + S[:-1]) * .5
    heel = (mid > .150) & (mid < .214) & (np.cos(A + np.pi / N) > -.26)
    toe = np.broadcast_to(mid > .326, heel.shape)
    panels = [panel(stage, "BlueGrey", faces[~(heel | toe)], (.116, .189, .302)),
              panel(stage, "Heel", faces[heel], (.77, .031, .009)),
              panel(stage, "Toe", faces[toe], (.77, .031, .009))]
    lengths = [sum(f[p] * n for p, n in zip(PARTS, LENGTHS)) for f in frames]
    visibility = root.CreateVisibilityAttr()
    keys = {0, len(frames) - 1}
    anchor = 0
    for i, length in enumerate(lengths):
        visibility.Set("inherited" if length > 0 else "invisible", i)
        if length - lengths[anchor] >= .012:
            anchor = i
            keys.add(i)
    for part in PARTS:
        active = [i for i, f in enumerate(frames) if f[part] > 0]
        if active:
            keys.update((max(0, active[0] - 1), active[0],
                         next((i for i in active if frames[i][part] >= 1), active[-1])))

    for i in sorted(keys):
        xyz, normals = cloth(lengths[i])
        for mesh, vertices in panels:
            points = Vt.Vec3fArray.FromNumpy(xyz[vertices].astype(np.float32))
            mesh.GetPointsAttr().Set(points, i)
            mesh.GetNormalsAttr().Set(Vt.Vec3fArray.FromNumpy(normals[vertices].astype(np.float32)), i)
            mesh.GetExtentAttr().Set(UsdGeom.PointBased.ComputeExtent(points), i)

    # Lower clear of the throat, then present the finished sock to the viewer.
    for i, frame in enumerate(frames):
        r = frame["release"]
        if not r and i and not frames[i - 1]["release"] and i + 1 < len(frames) and not frames[i + 1]["release"]:
            continue
        theta = smooth((r - .25) / .75) * np.pi / 2
        x, _, z = xyz.T
        projected = x * np.cos(theta) + z * np.sin(theta)
        centre = -(projected.min() + projected.max()) / 2
        drop = .094 * smooth(r / .25)
        shifted_z = -x * np.sin(theta) + z * np.cos(theta)
        target = -.355 - shifted_z.min()
        translation_z = -drop + (target + drop) * smooth((r - .25) / .32)
        if r >= .25:
            translation_z = min(translation_z, -.095 - shifted_z.max())
        offset.Set(Gf.Vec3d(centre * smooth((r - .25) / .25), -.09 * smooth((r - .24) / .13), translation_z), i)
        swing.Set(float(np.degrees(theta)), i)
