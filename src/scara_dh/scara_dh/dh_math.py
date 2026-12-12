"""Matrix arithmetic for Modern Robotics Appendix C / modified D-H."""
from math import cos, sin


def matmul4(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)]
            for i in range(4)]


def rot_x(alpha):
    c, s = cos(alpha), sin(alpha)
    return [[1., 0., 0., 0.], [0., c, -s, 0.],
            [0., s, c, 0.], [0., 0., 0., 1.]]


def rot_z(phi):
    c, s = cos(phi), sin(phi)
    return [[c, -s, 0., 0.], [s, c, 0., 0.],
            [0., 0., 1., 0.], [0., 0., 0., 1.]]


def trans_x(a):
    return [[1., 0., 0., a], [0., 1., 0., 0.],
            [0., 0., 1., 0.], [0., 0., 0., 1.]]


def trans_z(d):
    return [[1., 0., 0., 0.], [0., 1., 0., 0.],
            [0., 0., 1., d], [0., 0., 0., 1.]]


def dh_transform(alpha, a, d, phi):
    """A = RotX(alpha) @ TransX(a) @ TransZ(d) @ RotZ(phi)."""
    t = matmul4(rot_x(alpha), trans_x(a))
    t = matmul4(t, trans_z(d))
    return matmul4(t, rot_z(phi))


def pretty_matrix(matrix):
    """Format matrix for the existing interactive CLI."""
    return '\n'.join('  [' + ' '.join(f'{v: .6f}' for v in row) + ']'
                     for row in matrix)
