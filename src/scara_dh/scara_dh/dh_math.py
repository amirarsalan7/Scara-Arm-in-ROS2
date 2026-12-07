"""Minimal homogeneous-transform operations without third-party libraries.

Modern Robotics Appendix C uses modified Denavit-Hartenberg convention:
A_i = Rot_x(alpha_{i-1}) Trans_x(a_{i-1}) Trans_z(d_i) Rot_z(phi_i).
"""
from math import cos, sin


def identity4():
    """Return a 4x4 identity matrix as nested Python lists."""
    return [[float(i == j) for j in range(4)] for i in range(4)]


def matmul4(a, b):
    """C[i,j] = sum_{k=0}^3 A[i,k] * B[k,j]."""
    if len(a) != 4 or len(b) != 4 or any(len(row) != 4 for row in a) or any(len(row) != 4 for row in b):
        raise ValueError('Both matrices must be 4x4')
    return [[sum(a[i][k] * b[k][j] for k in range(4))
             for j in range(4)] for i in range(4)]


def rot_x(alpha):
    c, s = cos(alpha), sin(alpha)
    return [
        [1., 0., 0., 0.],
        [0., c, -s, 0.],
        [0., s, c, 0.],
        [0., 0., 0., 1.],
    ]


def rot_z(phi):
    c, s = cos(phi), sin(phi)
    return [
        [c, -s, 0., 0.],
        [s, c, 0., 0.],
        [0., 0., 1., 0.],
        [0., 0., 0., 1.],
    ]


def trans_x(distance):
    return [
        [1., 0., 0., distance],
        [0., 1., 0., 0.],
        [0., 0., 1., 0.],
        [0., 0., 0., 1.],
    ]


def trans_z(distance):
    return [
        [1., 0., 0., 0.],
        [0., 1., 0., 0.],
        [0., 0., 1., distance],
        [0., 0., 0., 1.],
    ]


def dh_transform(alpha, a, d, phi):
    """Modified D-H transform, using exact multiplication order from Appendix C."""
    t = matmul4(rot_x(alpha), trans_x(a))
    t = matmul4(t, trans_z(d))
    return matmul4(t, rot_z(phi))


def pretty_matrix(matrix):
    return '\n'.join('  [' + ' '.join(f'{v: .6f}' for v in row) + ']' for row in matrix)
