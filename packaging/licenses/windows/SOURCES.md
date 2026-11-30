# Windows package license sources

The following upstream license texts are included verbatim in Windows packages:

| File | Source |
| --- | --- |
| `Python-LICENSE.txt` | [CPython 3.13.17](https://github.com/python/cpython/blob/v3.13.17/LICENSE) |
| `Windows-CRT-LICENSE.txt` | [CPython 3.13.17 Windows build terms](https://github.com/python/cpython/blob/v3.13.17/PC/crtlicense.txt) |
| `OpenSSL-LICENSE.txt` | [OpenSSL 3.5.9](https://github.com/openssl/openssl/blob/openssl-3.5.9/LICENSE.txt) |
| `libffi-LICENSE.txt` | [libffi 3.4.4](https://github.com/libffi/libffi/blob/v3.4.4/LICENSE) |
| `zlib-LICENSE.txt` | [zlib 1.3.1](https://github.com/madler/zlib/blob/v1.3.1/LICENSE) |
| `SDL2-LICENSE.txt` | [SDL2 2.32.10](https://github.com/libsdl-org/SDL/blob/release-2.32.10/LICENSE.txt) |

SHA-256 checksums:

```text
78b12c3a81360b357002334f0e70ea0e92eebf7a9b358805c03c48484945f3bb  Python-LICENSE.txt
3c71b3ae243121f6f227374cd1ef7c59ed07b1969b330d0e947f91a3a1b3fd73  Windows-CRT-LICENSE.txt
7d5450cb2d142651b8afa315b5f238efc805dad827d91ba367d8516bc9d49e7a  OpenSSL-LICENSE.txt
2c9c2acb9743e6b007b91350475308aee44691d96aa20eacef8e199988c8c388  libffi-LICENSE.txt
845efc77857d485d91fb3e0b884aaa929368c717ae8186b66fe1ed2495753243  zlib-LICENSE.txt
97f35b302b361680ec1e891e95d2d52097bb95abff361434916d99dc1305f127  SDL2-LICENSE.txt
```

The CPython source version pins its OpenSSL, libffi and zlib dependencies in
[`PCbuild/get_externals.bat`](https://github.com/python/cpython/blob/v3.13.17/PCbuild/get_externals.bat).
The SDL2 2.32.10 x64 runtime DLL is also pinned by SHA-256:
`b37740a72a7a9706216df9f0134894bb7a850b356fd149398c67d874cbcfacb4`.
The package builder also copies Tcl/Tk `license.terms` files from the exact
CPython installation used to build the package and PyInstaller's `COPYING.txt`
from its installed distribution. The SDL2 license is pinned in this directory
and checked against its recorded SHA-256.
