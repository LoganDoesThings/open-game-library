#!/bin/sh
# Prefer the host's OpenSSL 3 when available. A core can load system libraries
# that require newer OpenSSL symbols than the copy bundled for Python.
# Keep the bundled library as the fallback on systems without OpenSSL 3.
for candidate in /usr/lib/x86_64-linux-gnu/libcrypto.so.3 /lib/x86_64-linux-gnu/libcrypto.so.3 /usr/lib64/libcrypto.so.3 /lib64/libcrypto.so.3 /usr/lib/libcrypto.so.3; do
 if [ -r "$candidate" ]; then
  LD_PRELOAD="$candidate${LD_PRELOAD:+:$LD_PRELOAD}"
  export LD_PRELOAD
  break
 fi
done
