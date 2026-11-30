# AppImage runtime license sources

The AppImage type-2 runtime help identifies these statically linked components.
The first release runtime reports AppImage/type2-runtime commit `fedfad5`.
License texts are copied from the upstream locations below:

| File | Source |
| --- | --- |
| `AppImage-runtime-LICENSE.txt` | [type2-runtime at fedfad5](https://github.com/AppImage/type2-runtime/blob/fedfad5/LICENSE) |
| `musl-COPYRIGHT.txt` | [musl COPYRIGHT](https://git.musl-libc.org/cgit/musl/tree/COPYRIGHT) |
| `libfuse-LGPL2.txt` | [libfuse LGPL2 terms](https://github.com/libfuse/libfuse/blob/master/LGPL2.txt) |
| `squashfuse-LICENSE.txt` | [squashfuse license](https://github.com/vasi/squashfuse/blob/master/LICENSE) |
| `zstd-LICENSE.txt` | [zstd license](https://github.com/facebook/zstd/blob/dev/LICENSE) |
| `zlib-LICENSE.txt` | [zlib 1.3.1 license](https://github.com/madler/zlib/blob/v1.3.1/LICENSE) |

SHA-256 checksums:

```text
aa154fc9070614bbe7921f89db11efd1dba7a1f3a41685958110e2230f9c0ca1  AppImage-runtime-LICENSE.txt
b870108ec5e7790e9f9919064f1b9421d62d5f9b0e6c230c6adf7ea2da62e97b  musl-COPYRIGHT.txt
dc626520dcd53a22f727af3ee42c770e56c97a64fe3adb063799d8ab032fe551  libfuse-LGPL2.txt
9e909cc8a8ba27b1a649c964cf9eda37de911f3138c2b64e6d2f01703904ac13  squashfuse-LICENSE.txt
7055266497633c9025b777c78eb7235af13922117480ed5c674677adc381c9d8  zstd-LICENSE.txt
845efc77857d485d91fb3e0b884aaa929368c717ae8186b66fe1ed2495753243  zlib-LICENSE.txt
```

The runtime help does not identify source revisions for every statically linked
component. These license files document the upstream terms but do not by
themselves establish that every binary component's redistribution conditions
have been fully satisfied.
