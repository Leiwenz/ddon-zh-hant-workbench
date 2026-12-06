"""Lossless DDON ARC/ARCC v7 font replacement using the Python standard library."""

from __future__ import annotations

import argparse
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path, PureWindowsPath
import re
import stat
import struct
import sys
import tempfile
from urllib.request import urlopen
import zipfile
import zlib


HEADER = struct.Struct("<4sHH")
INDEX = struct.Struct("<64sIIII")
BLOCK = struct.Struct("<II")
SIZE_MASK = (1 << 29) - 1
UINT32_MAX = (1 << 32) - 1
ARCC_KEY = b"ABB(DF2I8[{Y-oS_CCMy(@<}qR}WYX11M)w[5V.~CbjwM5q<F1Iab+-"
FONT_HASHES = {".gfd": 0x2D462600, ".tex": 0x241F5DEB}
FONT_SIGNATURES = {0x2D462600: b"GFD\0", 0x241F5DEB: b"TEX\0"}
ZIP_NAME = "DDON_Traditional_Chinese_fonts_mod.zip"
ZIP_URL = "https://raw.githubusercontent.com/Leiwenz/ddon-zh-hant-workbench/main/dist/" + ZIP_NAME
GMD_URL = (
    "https://raw.githubusercontent.com/Leiwenz/DDON-translation/refs/heads/"
    "zh-hant-s31-font-and-cleanup/Traditional%20Chinese/gmd.csv"
)
SCRIPT_DIR = Path(__file__).resolve().parent
COMPANION_TEX_SHA256 = {
    r"ui\00_font\ddo_font_jpn_win_01_id_hq": "50b3a4d5e849f1782b77910cce240d85a4a50ba7a66d1d8caaac26960e8237e6",
    r"ui\00_font\ddo_font_jpn_win_02_id_hq": "73bc8a85de990b989b8220e01276f529c922dda55139c438d72383d990c95edb",
    r"ui\00_font\ddo_font_jpn_win_03_id_hq": "cb372930fd0fd6addfe39658517b51d9922616cc3b8a5f1a4b0feb6871de848f",
    r"ui\00_font\ddo_font_jpn_win_04_id_hq": "9ea978faf56a36fdb06d4df153a9662f4fd8d003dcc078d7b139147df1e50d66",
    r"ui\00_font\ddo_font_jpn_win_05_id_hq": "5243aa11483c5a2806bdf125259ee986de3f512bd800e41283af2cf8e9b8e900",
    r"ui\00_font\ddo_font_jpn_win_06_id_hq": "374cab90b74df3b8140d761273795c43d59c7eb15b53816986c176b96fd31299",
    r"ui\00_font\ddo_font_jpn_win_07_id_hq": "d2e5f3c862130984e425352215d33474e10d00f001fa0bb012752f0f2b293c9f",
    r"ui\00_font\ddo_font_jpn_win_08_id_hq": "6de0eeb95b494e8bda35826aa6aefe004a1bd6780537b016037967f842e671ac",
    r"ui\00_font\ddo_font_jpn_win_09_id_hq": "ea300f8170e5420612a87cc85ebf8b07b3ec75867d11c1a1d78aed2a4dd84bb8",
    r"ui\00_font\ddo_font_jpn_01_id_hq": "1df4ef8446d11afab7f85fc511ac580d0b1da9fbe1c9c4883dba23fa4af39cb0",
    r"ui\00_font\ddo_font_jpn_02_id_hq": "8677e298ea1ab1b26da047c4f52d3ae305a73b1105ab84d0b4465335e0235af4",
    r"ui\00_font\ddo_font_jpn_03_id_hq": "df6259a96302c430dd9128ce5a61cb311dba0f51f1d5f60c1147db19d8bf5bc2",
    r"ui\00_font\ddo_font_jpn_04_id_hq": "5e799b3e1b39007a5006171e33a29bb5961d3e715b0a0aa25258d30c967b0315",
}
_RESOLVED_ZIP_SOURCE = ""

# Blowfish's initial P-array and four S-boxes, from the hexadecimal digits of pi.
# https://www.schneier.com/academic/blowfish/
BLOWFISH_PI = bytes.fromhex("""
243f6a88 85a308d3 13198a2e 03707344 a4093822 299f31d0 082efa98 ec4e6c89 452821e6 38d01377
be5466cf 34e90c6c c0ac29b7 c97c50dd 3f84d5b5 b5470917 9216d5d9 8979fb1b d1310ba6 98dfb5ac
2ffd72db d01adfb7 b8e1afed 6a267e96 ba7c9045 f12c7f99 24a19947 b3916cf7 0801f2e2 858efc16
636920d8 71574e69 a458fea3 f4933d7e 0d95748f 728eb658 718bcd58 82154aee 7b54a41d c25a59b5
9c30d539 2af26013 c5d1b023 286085f0 ca417918 b8db38ef 8e79dcb0 603a180e 6c9e0e8b b01e8a3e
d71577c1 bd314b27 78af2fda 55605c60 e65525f3 aa55ab94 57489862 63e81440 55ca396a 2aab10b6
b4cc5c34 1141e8ce a15486af 7c72e993 b3ee1411 636fbc2a 2ba9c55d 741831f6 ce5c3e16 9b87931e
afd6ba33 6c24cf5c 7a325381 28958677 3b8f4898 6b4bb9af c4bfe81b 66282193 61d809cc fb21a991
487cac60 5dec8032 ef845d5d e98575b1 dc262302 eb651b88 23893e81 d396acc5 0f6d6ff3 83f44239
2e0b4482 a4842004 69c8f04a 9e1f9b5e 21c66842 f6e96c9a 670c9c61 abd388f0 6a51a0d2 d8542f68
960fa728 ab5133a3 6eef0b6c 137a3be4 ba3bf050 7efb2a98 a1f1651d 39af0176 66ca593e 82430e88
8cee8619 456f9fb4 7d84a5c3 3b8b5ebe e06f75d8 85c12073 401a449f 56c16aa6 4ed3aa62 363f7706
1bfedf72 429b023d 37d0d724 d00a1248 db0fead3 49f1c09b 075372c9 80991b7b 25d479d8 f6e8def7
e3fe501a b6794c3b 976ce0bd 04c006ba c1a94fb6 409f60c4 5e5c9ec2 196a2463 68fb6faf 3e6c53b5
1339b2eb 3b52ec6f 6dfc511f 9b30952c cc814544 af5ebd09 bee3d004 de334afd 660f2807 192e4bb3
c0cba857 45c8740f d20b5f39 b9d3fbdb 5579c0bd 1a60320a d6a100c6 402c7279 679f25fe fb1fa3cc
8ea5e9f8 db3222f8 3c7516df fd616b15 2f501ec8 ad0552ab 323db5fa fd238760 53317b48 3e00df82
9e5c57bb ca6f8ca0 1a87562e df1769db d542a8f6 287effc3 ac6732c6 8c4f5573 695b27b0 bbca58c8
e1ffa35d b8f011a0 10fa3d98 fd2183b8 4afcb56c 2dd1d35b 9a53e479 b6f84565 d28e49bc 4bfb9790
e1ddf2da a4cb7e33 62fb1341 cee4c6e8 ef20cada 36774c01 d07e9efe 2bf11fb4 95dbda4d ae909198
eaad8e71 6b93d5a0 d08ed1d0 afc725e0 8e3c5b2f 8e7594b7 8ff6e2fb f2122b64 8888b812 900df01c
4fad5ea0 688fc31c d1cff191 b3a8c1ad 2f2f2218 be0e1777 ea752dfe 8b021fa1 e5a0cc0f b56f74e8
18acf3d6 ce89e299 b4a84fe0 fd13e0b7 7cc43b81 d2ada8d9 165fa266 80957705 93cc7314 211a1477
e6ad2065 77b5fa86 c75442f5 fb9d35cf ebcdaf0c 7b3e89a0 d6411bd3 ae1e7e49 00250e2d 2071b35e
226800bb 57b8e0af 2464369b f009b91e 5563911d 59dfa6aa 78c14389 d95a537f 207d5ba2 02e5b9c5
83260376 6295cfa9 11c81968 4e734a41 b3472dca 7b14a94a 1b510052 9a532915 d60f573f bc9bc6e4
2b60a476 81e67400 08ba6fb5 571be91f f296ec6b 2a0dd915 b6636521 e7b9f9b6 ff34052e c5855664
53b02d5d a99f8fa1 08ba4799 6e85076a 4b7a70e9 b5b32944 db75092e c4192623 ad6ea6b0 49a7df7d
9cee60b8 8fedb266 ecaa8c71 699a17ff 5664526c c2b19ee1 193602a5 75094c29 a0591340 e4183a3e
3f54989a 5b429d65 6b8fe4d6 99f73fd6 a1d29c07 efe830f5 4d2d38e6 f0255dc1 4cdd2086 8470eb26
6382e9c6 021ecc5e 09686b3f 3ebaefc9 3c971814 6b6a70a1 687f3584 52a0e286 b79c5305 aa500737
3e07841c 7fdeae5c 8e7d44ec 5716f2b8 b03ada37 f0500c0d f01c1f04 0200b3ff ae0cf51a 3cb574b2
25837a58 dc0921bd d19113f9 7ca92ff6 94324773 22f54701 3ae5e581 37c2dadc c8b57634 9af3dda7
a9446146 0fd0030e ecc8c73e a4751e41 e238cd99 3bea0e2f 3280bba1 183eb331 4e548b38 4f6db908
6f420d03 f60a04bf 2cb81290 24977c79 5679b072 bcaf89af de9a771f d9930810 b38bae12 dccf3f2e
5512721f 2e6b7124 501adde6 9f84cd87 7a584718 7408da17 bc9f9abc e94b7d8c ec7aec3a db851dfa
63094366 c464c3d2 ef1c1847 3215d908 dd433b37 24c2ba16 12a14d43 2a65c451 50940002 133ae4dd
71dff89e 10314e55 81ac77d6 5f11199b 043556f1 d7a3c76b 3c11183b 5924a509 f28fe6ed 97f1fbfa
9ebabf2c 1e153c6e 86e34570 eae96fb1 860e5e0a 5a3e2ab3 771fe71c 4e3d06fa 2965dcb9 99e71d0f
803e89d6 5266c825 2e4cc978 9c10b36a c6150eba 94e2ea78 a5fc3c53 1e0a2df4 f2f74ea7 361d2b3d
1939260f 19c27960 5223a708 f71312b6 ebadfe6e eac31f66 e3bc4595 a67bc883 b17f37d1 018cff28
c332ddef be6c5aa5 65582185 68ab9802 eecea50f db2f953b 2aef7dad 5b6e2f84 1521b628 29076170
ecdd4775 619f1510 13cca830 eb61bd96 0334fe1e aa0363cf b5735c90 4c70a239 d59e9e0b cbaade14
eecc86bc 60622ca7 9cab5cab b2f3846e 648b1eaf 19bdf0ca a02369b9 655abb50 40685a32 3c2ab4b3
319ee9d5 c021b8f7 9b540b19 875fa099 95f7997e 623d7da8 f837889a 97e32d77 11ed935f 16681281
0e358829 c7e61fd6 96dedfa1 7858ba99 57f584a5 1b227263 9b83c3ff 1ac24696 cdb30aeb 532e3054
8fd948e4 6dbc3128 58ebf2ef 34c6ffea fe28ed61 ee7c3c73 5d4a14d9 e864b7e3 42105d14 203e13e0
45eee2b6 a3aaabea db6c4f15 facb4fd0 c742f442 ef6abbb5 654f3b1d 41cd2105 d81e799e 86854dc7
e44b476a 3d816250 cf62a1f2 5b8d2646 fc8883a0 c1c7b6a3 7f1524c3 69cb7492 47848a0b 5692b285
095bbf00 ad19489d 1462b174 23820e00 58428d2a 0c55f5ea 1dadf43e 233f7061 3372f092 8d937e41
d65fecf1 6c223bdb 7cde3759 cbee7460 4085f2a7 ce77326e a6078084 19f8509e e8efd855 61d99735
a969a7aa c50c06c2 5a04abfc 800bcadc 9e447a2e c3453484 fdd56705 0e1e9ec9 db73dbd3 105588cd
675fda79 e3674340 c5c43465 713e38d8 3d28f89e f16dff20 153e21e7 8fb03d4a e6e39f2b db83adf7
e93d5a68 948140f7 f64c261c 94692934 411520f7 7602d4f7 bcf46b2e d4a20068 d4082471 3320f46a
43b7d4b7 500061af 1e39f62e 97244546 14214f74 bf8b8840 4d95fc1d 96b591af 70f4ddd3 66a02f45
bfbc09ec 03bd9785 7fac6dd0 31cb8504 96eb27b3 55fd3941 da2547e6 abca0a9a 28507825 530429f4
0a2c86da e9b66dfb 68dc1462 d7486900 680ec0a4 27a18dee 4f3ffea2 e887ad8c b58ce006 7af4d6b6
aace1e7c d3375fec ce78a399 406b2a42 20fe9e35 d9f385b9 ee39d7ab 3b124e8b 1dc9faf7 4b6d1856
26a36631 eae397b2 3a6efa74 dd5b4332 6841e7f7 ca7820fb fb0af54e d8feb397 454056ac ba489527
55533a3a 20838d87 fe6ba9b7 d096954b 55a867bc a1159a58 cca92963 99e1db33 a62a4a56 3f3125f9
5ef47e1c 9029317c fdf8e802 04272f70 80bb155c 05282ce3 95c11548 e4c66d22 48c1133f c70f86dc
07f9c9ee 41041f0f 404779a4 5d886e17 325f51eb d59bc0d1 f2bcc18f 41113564 257b7834 602a9c60
dff8e8a3 1f636c1b 0e12b4c2 02e1329e af664fd1 cad18115 6b2395e0 333e92e1 3b240b62 eebeb922
85b2a20e e6ba0d99 de720c8c 2da2f728 d0127845 95b794fd 647d0862 e7ccf5f0 5449a36f 877d48fa
c39dfd27 f33e8d1e 0a476341 992eff74 3a6f6eab f4f8fd37 a812dc60 a1ebddf8 991be14c db6e6b0d
c67b5510 6d672c37 2765d43b dcd0e804 f1290dc7 cc00ffa3 b5390f92 690fed0b 667b9ffb cedb7d9c
a091cf0b d9155ea3 bb132f88 515bad24 7b9479bf 763bd6eb 37392eb3 cc115979 8026e297 f42e312d
6842ada7 c66a2b3b 12754ccc 782ef11c 6a124237 b79251e7 06a1bbe6 4bfb6350 1a6b1018 11caedfa
3d25bdd8 e2e1c3c9 44421659 0a121386 d90cec6e d5abea2a 64af674e da86a85f bebfe988 64e4c3fe
9dbc8057 f0f7c086 60787bf8 6003604d d1fd8346 f6381fb0 7745ae04 d736fccc 83426b33 f01eab71
b0804187 3c005e5f 77a057be bde8ae24 55464299 bf582e61 4e58f48f f2ddfda2 f474ef38 8789bdc2
5366f9c3 c8b38e74 b475f255 46fcd9b9 7aeb2661 8b1ddf84 846a0e79 915f95e2 466e598e 20b45770
8cd55591 c902de4c b90bace1 bb8205d0 11a86248 7574a99e b77f19b6 e0a9dc09 662d09a1 c4324633
e85a1f02 09f0be8c 4a99a025 1d6efe10 1ab93d1d 0ba5a4df a186f20f 2868f169 dcb7da83 573906fe
a1e2ce9b 4fcd7f52 50115e01 a70683fa a002b5c4 0de6d027 9af88c27 773f8641 c3604c06 61a806b5
f0177a28 c0f586e0 006058aa 30dc7d62 11e69ed7 2338ea63 53c2dd94 c2c21634 bbcbee56 90bcb6de
ebfc7da1 ce591d76 6f05e409 4b7c0188 39720a3d 7c927c24 86e3725f 724d9db9 1ac15bb4 d39eb8fc
ed545578 08fca5b5 d83d7cd3 4dad0fc4 1e50ef5e b161e6f8 a28514d9 6c51133c 6fd5c7e7 56e14ec4
362abfce ddc6c837 d79a3234 92638212 670efa8e 406000e0 3a39ce37 d3faf5cf abc27737 5ac52d1b
5cb0679e 4fa33742 d3822740 99bc9bbe d5118e9d bf0f7315 d62d1c7e c700c47b b78c1b6b 21a19045
b26eb1be 6a366eb4 5748ab2f bc946e79 c6a376d2 6549c2c8 530ff8ee 468dde7d d5730a1d 4cd04dc6
2939bbdb a9ba4650 ac9526e8 be5ee304 a1fad5f0 6a2d519a 63ef8ce2 9a86ee22 c089c2b8 43242ef6
a51e03aa 9cf2d0a4 83c061ba 9be96a4d 8fe51550 ba645bd6 2826a2f9 a73a3ae1 4ba99586 ef5562e9
c72fefd3 f752f7da 3f046f69 77fa0a59 80e4a915 87b08601 9b09e6ad 3b3ee593 e990fd5a 9e34d797
2cf0b7d9 022b8b51 96d5ac3a 017da67d d1cf3ed6 7c7d2d28 1f9f25cf adf2b89b 5ad6b472 5a88f54c
e029ac71 e019a5e6 47b0acfd ed93fa9b e8d3c48d 283b57cc f8d56629 79132e28 785f0191 ed756055
f7960e44 e3d35e8c 15056dd4 88f46dba 03a16125 0564f0bd c3eb9e15 3c9057a2 97271aec a93a072a
1b3f6d9b 1e6321f5 f59c66fb 26dcf319 7533d928 b155fdf5 03563482 8aba3cbb 28517711 c20ad9f8
abcc5167 ccad925f 4de81751 3830dc8e 379d5862 9320f991 ea7a90c2 fb3e7bce 5121ce64 774fbe32
a8b6e37e c3293d46 48de5369 6413e680 a2ae0810 dd6db224 69852dfd 09072166 b39a460a 6445c0dd
586cdecf 1c20c8ae 5bbef7dd 1b588d40 ccd2017f 6bb4e3bb dda26a7e 3a59ff45 3e350a44 bcb4cdd5
72eacea8 fa6484bb 8d6612ae bf3c6f47 d29be463 542f5d9e aec2771b f64e6370 740e0d8d e75b1357
f8721671 af537d5d 4040cb08 4eb4e2cc 34d2466a 0115af84 e1b00428 95983a1d 06b89fb4 ce6ea048
6f3f3b82 3520ab82 011a1d4b 277227f8 611560b1 e7933fdc bb3a792b 344525bd a08839e1 51ce794b
2f32c9b7 a01fbac9 e01cc87e bcc7d1f6 cf0111c3 a1e8aac7 1a908749 d44fbd9a d0dadecb d50ada38
0339c32a c6913667 8df9317c e0b12b4f f79e59b7 43f5bb3a f2d519ff 27d9459c bf97222c 15e6fc2a
0f91fc71 9b941525 fae59361 ceb69ceb c2a86459 12baa8d1 b6c1075e e3056a0c 10d25065 cb03a442
e0ec6e0e 1698db3b 4c98a0be 3278e964 9f1f9532 e0d392df d3a0342b 8971f21e 1b0a7441 4ba3348c
c5be7120 c37632d8 df359f8d 9b992f2e e60b6f47 0fe3f11d e54cda54 1edad891 ce6279cf cd3e7e6f
1618b166 fd2c1d05 848fd2c5 f6fb2299 f523f357 a6327623 93a83531 56cccd02 acf08162 5a75ebb5
6e163697 88d273cc de966292 81b949d0 4c50901b 71c65614 e6c6c7bd 327a140a 45e1d006 c3f27b9a
c9aa53fd 62a80f00 bb25bfe2 35bdd2f6 71126905 b2040222 b6cbcf7c cd769c2b 53113ec0 1640e3d3
38abbd60 2547adf0 ba38209c f746ce76 77afa1c5 20756060 85cbfe4e 8ae88dd8 7aaaf9b0 4cf9aa7e
1948c25c 02fb8a8c 01c36ae4 d6ebe1f9 90d4f869 a65cdea0 3f09252d c208e69f b74e6132 ce77e25b
578fdfe3 3ac372e6
""")


class BlowfishCompat:
    """Standard Blowfish key schedule, little-endian 32-bit halves in ECB."""

    def __init__(self, key: bytes):
        if not 1 <= len(key) <= 56:
            raise ValueError("Blowfish 密钥长度须在 1 到 56 字节之间")
        words = struct.unpack(">1042I", BLOWFISH_PI)
        p = list(words[:18])
        boxes = [list(words[start:start + 256]) for start in range(18, 1042, 256)]
        cyclic_key = (key * ((72 + len(key) - 1) // len(key)))[:72]
        for index, word in enumerate(struct.unpack(">18I", cyclic_key)):
            p[index] ^= word

        self.boxes = boxes
        left = right = 0
        for table in (p, *boxes):
            for index in range(0, len(table), 2):
                left, right = self._rounds(left, right, p)
                table[index:index + 2] = left, right
        self.encrypt_p = tuple(p)
        self.decrypt_p = tuple(reversed(p))

    def _rounds(self, left: int, right: int, p) -> tuple[int, int]:
        s0, s1, s2, s3 = self.boxes
        for index in range(16):
            left ^= p[index]
            mixed = (s0[left >> 24] + s1[(left >> 16) & 255]) & UINT32_MAX
            mixed = ((mixed ^ s2[(left >> 8) & 255]) + s3[left & 255]) & UINT32_MAX
            left, right = right ^ mixed, left
        return right ^ p[17], left ^ p[16]

    def ecb(self, data: bytes, *, decrypt: bool = False) -> bytes:
        if decrypt and len(data) % BLOCK.size:
            raise ValueError("ARCC 加密区长度须为 8 字节的倍数")
        data += bytes(-len(data) % BLOCK.size)
        output = bytearray(len(data))
        p = self.decrypt_p if decrypt else self.encrypt_p
        for offset, (left, right) in enumerate(BLOCK.iter_unpack(data)):
            BLOCK.pack_into(output, offset * BLOCK.size, *self._rounds(left, right, p))
        return bytes(output)


@lru_cache(maxsize=1)
def arcc_cipher() -> BlowfishCompat:
    return BlowfishCompat(ARCC_KEY)


@lru_cache(maxsize=16)
def encode_member(raw: bytes, compression: int, encrypted: bool) -> bytes:
    # ArcArchive uses the flag as a Deflater level. zlib emits the same stream format.
    stored = zlib.compress(raw, compression)
    return arcc_cipher().ecb(stored) if encrypted else stored


@dataclass(frozen=True)
class ArcEntry:
    name_field: bytes
    ext_hash: int
    stored_size: int
    size_and_flags: int
    offset: int

    @property
    def name(self) -> str:
        return self.name_field.split(b"\0", 1)[0].decode("utf-8", errors="replace")

    @property
    def raw_size(self) -> int:
        return self.size_and_flags & SIZE_MASK

    @property
    def compression(self) -> int:
        return self.size_and_flags >> 29

    @property
    def end(self) -> int:
        return self.offset + self.stored_size


class ArcArchive:
    """Read v7 index records and splice replacements into the original data layout.

    Reference: Arrowgene.DragonsDogmaOnline, Arrowgene.Ddon.Client/ArcArchive.cs
    and Arrowgene.Ddon.Shared/Crypto/BlowFish.cs. ARCC encrypts both records
    and member streams. Header bytes and gaps outside those ranges are plain.
    """

    def __init__(self, data: bytes):
        if len(data) < HEADER.size:
            raise ValueError("ARC 文件头不完整")
        self.magic, self.version, count = HEADER.unpack_from(data)
        if self.magic not in (b"ARC\0", b"ARCC") or self.version != 7:
            raise ValueError(f"不支持的 ARC 格式 {self.magic!r} v{self.version}")
        self.data = data
        self.encrypted = self.magic == b"ARCC"
        self.index_end = HEADER.size + count * INDEX.size
        if self.index_end > len(data):
            raise ValueError("ARC 索引表不完整")
        records = data[HEADER.size:self.index_end]
        if self.encrypted:
            records = arcc_cipher().ecb(records, decrypt=True)
        self.entries = tuple(ArcEntry(*fields) for fields in INDEX.iter_unpack(records))
        self.data_order = sorted(
            range(len(self.entries)),
            key=lambda number: (self.entries[number].offset, self.entries[number].stored_size),
        )
        end = self.index_end
        for number in self.data_order:
            entry = self.entries[number]
            if entry.offset < end or entry.end > len(data):
                raise ValueError(f"ARC 成员范围无效或重叠：{entry.name}")
            if self.encrypted and (not entry.stored_size or entry.stored_size % BLOCK.size):
                raise ValueError(f"ARCC 成员长度未按 8 字节对齐：{entry.name}")
            end = entry.end

    def try_find(self, name: str, ext_hash: int) -> int:
        lookup_name = name.replace("/", "\\").casefold()
        matches = [
            number for number, entry in enumerate(self.entries)
            if entry.ext_hash == ext_hash
            and entry.name.replace("/", "\\").casefold() == lookup_name
        ]
        if not matches:
            return -1
        if len(matches) > 1:
            return -2
        return matches[0]

    def list_font_entries(self) -> list[str]:
        return [
            f"{entry.name} (0x{entry.ext_hash:08X}, {entry.raw_size}B)"
            for entry in self.entries
            if "font" in entry.name.lower()
        ]

    def find(self, name: str, ext_hash: int) -> int:
        lookup_name = name.replace("/", "\\").casefold()
        matches = [
            number for number, entry in enumerate(self.entries)
            if entry.ext_hash == ext_hash
            and entry.name.replace("/", "\\").casefold() == lookup_name
        ]
        if len(matches) != 1:
            raise ValueError(f"预期恰好一个字体成员，找到 {len(matches)} 个：{name}.{ext_hash:08X}")
        return matches[0]

    def stored_bytes(self, number: int) -> bytes:
        entry = self.entries[number]
        return self.data[entry.offset:entry.end]

    def read(self, number: int) -> bytes:
        return self._decode_member(number)[0]

    def _decode_member(self, number: int) -> tuple[bytes, bool]:
        entry = self.entries[number]
        stored = self.stored_bytes(number)
        if self.encrypted:
            stored = arcc_cipher().ecb(stored, decrypt=True)
        # Some plain ARC members are stored directly. The existing font builder
        # also falls back to raw bytes when the zlib stream is absent.
        can_be_raw = not self.encrypted and entry.stored_size == entry.raw_size
        decoder = zlib.decompressobj()
        try:
            raw = decoder.decompress(stored, entry.raw_size + 1)
        except zlib.error as exc:
            if can_be_raw:
                return stored, False
            raise ValueError(f"成员 zlib 解压失败：{entry.name}（{exc}）") from exc
        if decoder.eof and len(raw) == entry.raw_size:
            return raw, True
        if can_be_raw:
            return stored, False
        raise ValueError(f"成员 zlib 流不完整或原始大小不符：{entry.name}")

    def rebuild(self, replacements: dict[int, bytes]) -> bytes:
        if not replacements:
            return self.data
        if any(not 0 <= number < len(self.entries) for number in replacements):
            raise ValueError("替换成员的索引超出范围")

        # Keep physical data order, including the original prefix, gaps and trailer.
        output = bytearray(self.data[:self.index_end])
        cursor = self.index_end
        for number in self.data_order:
            entry = self.entries[number]
            output.extend(self.data[cursor:entry.offset])
            offset = len(output)
            stored_size = entry.stored_size
            size_and_flags = entry.size_and_flags
            if number in replacements:
                raw = replacements[number]
                if len(raw) > SIZE_MASK:
                    raise ValueError(f"字体原始大小超出 v7 字段范围：{entry.name}")
                compressed = (
                    self.encrypted or entry.stored_size != entry.raw_size
                    or self._decode_member(number)[1]
                )
                stored = encode_member(raw, entry.compression, self.encrypted) if compressed else raw
                stored_size = len(stored)
                size_and_flags = (entry.compression << 29) | len(raw)
            else:
                stored = self.stored_bytes(number)
            if max(offset, stored_size) > UINT32_MAX:
                raise ValueError(f"成员偏移或压缩大小超出 v7 字段范围：{entry.name}")
            if (stored_size, size_and_flags, offset) != (
                entry.stored_size, entry.size_and_flags, entry.offset
            ):
                record = INDEX.pack(entry.name_field, entry.ext_hash, stored_size, size_and_flags, offset)
                if self.encrypted:
                    record = arcc_cipher().ecb(record)
                start = HEADER.size + number * INDEX.size
                output[start:start + INDEX.size] = record
            output.extend(stored)
            cursor = entry.end
        output.extend(self.data[cursor:])
        return bytes(output)


def relative_parts(value: str) -> tuple[str, ...]:
    if not isinstance(value, str):
        raise ValueError(f"预期相对路径，收到 {value!r}")
    parts = tuple(value.replace("\\", "/").split("/"))
    if any(
        not part or part in (".", "..") or part.endswith((" ", "."))
        or re.search(r'[<>:"|?*\x00-\x1f]', part) or PureWindowsPath(part).is_reserved()
        for part in parts
    ):
        raise ValueError(f"不安全的相对路径：{value!r}")
    return parts


def arc_relative(value: str) -> str:
    parts = relative_parts(value)
    if Path(parts[-1]).suffix.casefold() != ".arc":
        raise ValueError(f"预期 .arc 路径：{value!r}")
    return "/".join(parts)


def confined(root: Path, relative: str) -> Path:
    path = root.joinpath(*relative_parts(relative))
    if path.resolve() != path:
        raise ValueError(f"路径经过符号链接或目录联接：{path}")
    return path


@dataclass(frozen=True)
class Font:
    name: str
    ext_hash: int
    data: bytes
    digest: str
    destination: str


def _parse_manifest_entries(manifest_text: str, read_entry, source_label: str) -> dict[str, list[Font]]:
    packs: dict[str, list[Font]] = {}
    archive_names: dict[str, str] = {}
    payloads: dict[str, tuple[bytes, str]] = {}
    seen = set()
    manifest = json.loads(manifest_text)
    for group in manifest["arcs"]:
        for action in group["actions"]:
            if action["action"] != "replace":
                continue
            relative = arc_relative(group["arc"])
            relative = archive_names.setdefault(relative.casefold(), relative)
            src = "/".join(relative_parts(action["src"]))
            dst = relative_parts(action["dst"])
            if len(dst) < 3 or tuple(part.casefold() for part in dst[:2]) != ("ui", "00_font"):
                raise ValueError(f"替换目标须位于 ui\\00_font：{action['dst']}")
            stem, dst_ext = os.path.splitext(dst[-1])
            src_ext = Path(src).suffix.casefold()
            src_hash = FONT_HASHES.get(src_ext)
            if re.fullmatch(r"\.[0-9a-f]{8}", src_ext):
                src_hash = int(src_ext[1:], 16)
            dst_hash = FONT_HASHES.get(dst_ext.casefold()) if dst_ext else src_hash
            if dst_hash not in FONT_SIGNATURES or (src_hash is not None and src_hash != dst_hash):
                raise ValueError(f"清单字体扩展名或哈希不符：{src} → {action['dst']}")
            name = "\\".join((*dst[:-1], stem))
            key = (relative, name.casefold(), dst_hash)
            if key in seen:
                raise ValueError(f"清单重复替换成员：{relative} / {action['dst']}")
            seen.add(key)
            if src not in payloads:
                payload = read_entry(src)
                payloads[src] = payload, sha256(payload).hexdigest()
            payload, digest = payloads[src]
            if payload[:4] != FONT_SIGNATURES[dst_hash]:
                raise ValueError(f"{source_label} 字体文件类型不符：{src}")
            packs.setdefault(relative, []).append(Font(name, dst_hash, payload, digest, action["dst"]))
    if not packs:
        raise ValueError("manifest.json 没有可注入的字体替换项")
    return packs


def read_manifest(source) -> dict[str, list[Font]]:
    with zipfile.ZipFile(source) as archive:
        manifest_text = archive.read("manifest.json").decode("utf-8-sig")

        def read_zip_entry(src: str) -> bytes:
            if sum(info.filename == src for info in archive.infolist()) != 1:
                raise ValueError(f"ZIP 字体文件缺失或重名：{src}")
            return archive.read(src)

        return _parse_manifest_entries(manifest_text, read_zip_entry, "ZIP")


def read_manifest_dir(dir_path: Path) -> dict[str, list[Font]]:
    resolved = dir_path.resolve()
    manifest_file = confined(resolved, "manifest.json")
    if not manifest_file.is_file():
        raise ValueError(f"字库目录中找不到 manifest.json：{resolved}")
    manifest_text = manifest_file.read_text(encoding="utf-8-sig")

    def read_dir_entry(src: str) -> bytes:
        entry_path = confined(resolved, src)
        if not entry_path.is_file():
            raise ValueError(f"字库目录中缺少字体文件：{src} ({entry_path})")
        return entry_path.read_bytes()

    return _parse_manifest_entries(manifest_text, read_dir_entry, "目录")


@contextmanager
def staged_file(target: Path, data: bytes):
    fd, name = tempfile.mkstemp(prefix=f".{target.name}.", suffix=".tmp", dir=target.parent)
    path = Path(name)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        yield path
    finally:
        path.unlink(missing_ok=True)


def atomic_write(target: Path, data: bytes) -> None:
    with staged_file(target, data) as temporary:
        os.replace(temporary, target)


def load_pack(args) -> dict[str, list[Font]]:
    global _RESOLVED_ZIP_SOURCE
    if args.download:
        with urlopen(ZIP_URL, timeout=60) as response:
            data = response.read()
        packs = read_manifest(BytesIO(data))
        _RESOLVED_ZIP_SOURCE = ZIP_URL
        if not (args.dry_run or args.verify):
            cache = confined(SCRIPT_DIR, f"cache/{ZIP_NAME}")
            cache.parent.mkdir(parents=True, exist_ok=True)
            atomic_write(cache, data)
            print(f"已缓存字库 ZIP：{cache}")
        else:
            print(f"已读取远程字库 ZIP：{ZIP_URL}")
        return packs

    if args.zip is not None:
        path = args.zip
        if path.is_dir():
            _RESOLVED_ZIP_SOURCE = str(path.resolve())
            print(f"字库目录：{path}")
            return read_manifest_dir(path)
    else:
        dir_candidates = (
            SCRIPT_DIR.parent / "fonts_pack",
            SCRIPT_DIR / "fonts_pack",
        )
        font_dir = next((d for d in dir_candidates if (d / "manifest.json").is_file()), None)
        if font_dir is not None:
            _RESOLVED_ZIP_SOURCE = str(font_dir.resolve())
            print(f"字库目录：{font_dir}")
            return read_manifest_dir(font_dir)

        candidates = (
            SCRIPT_DIR.parent / "dist" / ZIP_NAME,
            SCRIPT_DIR / ZIP_NAME,
            SCRIPT_DIR.parent / ZIP_NAME,
            SCRIPT_DIR / "cache" / ZIP_NAME,
        )
        path = next((candidate for candidate in candidates if candidate.is_file()), None)
        if path is None:
            raise ValueError(f"未找到 {ZIP_NAME}，请使用 --zip 指定文件或传入 --download")
    _RESOLVED_ZIP_SOURCE = str(path.resolve())
    print(f"字库 ZIP：{path}")
    return read_manifest(path)


@contextmanager
def write_lock(backup_root: Path):
    """Serialize writers for a client. The OS releases this lock on process exit."""
    backup_root.mkdir(exist_ok=True)
    with confined(backup_root, ".lock").open("a+b") as stream:
        stream.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise ValueError(f"该客户端已有注入或还原任务：{backup_root.parent}") from exc
        yield


def read_backup_meta(path: Path) -> dict:
    try:
        records = json.loads(path.read_text(encoding="utf-8"))["archives"]
    except FileNotFoundError:
        return {}
    names = set()
    for relative, record in records.items():
        if arc_relative(relative) != relative or relative.casefold() in names:
            raise ValueError(f"备份清单路径非规范或重复：{relative}")
        names.add(relative.casefold())
        if not re.fullmatch(r"[0-9a-f]{64}", record["sha256"]):
            raise ValueError(f"备份清单 SHA256 无效：{relative}")
        datetime.fromisoformat(record["created_at"])
    return records


def backup_original(path: Path, data: bytes, expected: str | None) -> dict:
    if expected is None and not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with staged_file(path, data) as temporary:
            # Windows rename is atomic and fails if the destination already exists.
            if os.name == "nt":
                os.rename(temporary, path)
            else:
                os.link(temporary, path)
    original = path.read_bytes()
    digest = sha256(original).hexdigest()
    if expected is not None and digest != expected:
        raise ValueError(f"原版备份 SHA256 不符：{path}")
    if expected is None:
        # A previous run may have stopped after copying the backup but before
        # publishing metadata. Retain that copy and validate its archive format.
        ArcArchive(original)
    created = datetime.fromtimestamp(path.stat().st_mtime, timezone.utc)
    return {"sha256": digest, "created_at": created.isoformat()}


@dataclass(frozen=True)
class PlannedArchive:
    relative: str
    path: Path
    before: str
    staged: Path


def apply_plans(rom: Path, game: Path, plans: list[PlannedArchive]) -> None:
    backup_root = confined(game, "_zh_font_backup")
    with write_lock(backup_root):
        meta_path = confined(backup_root, "backup_meta.json")
        records = read_backup_meta(meta_path)
        recorded_names = {relative.casefold(): relative for relative in records}
        new_records = dict(records)
        for plan in plans:
            original = confined(rom, plan.relative).read_bytes()
            if sha256(original).hexdigest() != plan.before:
                raise ValueError(f"预演后归档已被其他进程修改，请重试：{plan.path}")
            relative = recorded_names.get(plan.relative.casefold(), plan.relative)
            backup = confined(backup_root, f"rom/{relative}")
            record = records.get(relative)
            checked = backup_original(backup, original, record["sha256"] if record else None)
            new_records[relative] = record or checked
        if new_records != records:
            data = json.dumps({"archives": new_records}, ensure_ascii=False, indent=2) + "\n"
            atomic_write(meta_path, data.encode("utf-8"))

        # Publish every original backup before replacing any live archive.
        for plan in plans:
            if sha256(confined(rom, plan.relative).read_bytes()).hexdigest() != plan.before:
                raise ValueError(f"归档已被其他进程修改，请重试：{plan.path}")
            os.replace(plan.staged, plan.path)
            print(f"[已注入] {plan.relative}")


def restore(game: Path, rom: Path) -> None:
    backup_root = confined(game, "_zh_font_backup")
    if not backup_root.is_dir():
        raise ValueError(f"找不到原版备份目录：{backup_root}")
    with write_lock(backup_root), ExitStack() as stack:
        records = read_backup_meta(confined(backup_root, "backup_meta.json"))
        if not records:
            raise ValueError("找不到已记录的原版归档备份")
        staged = []
        for relative, record in records.items():
            backup = confined(backup_root, f"rom/{relative}")
            data = backup.read_bytes()
            if sha256(data).hexdigest() != record["sha256"]:
                raise ValueError(f"原版备份 SHA256 不符：{backup}")
            target = confined(rom, relative)
            target.parent.mkdir(parents=True, exist_ok=True)
            staged.append((target, stack.enter_context(staged_file(target, data)), relative))
        for target, temporary, relative in staged:
            confined(rom, relative)
            os.replace(temporary, target)
            print(f"[已还原] {relative}")
        print(f"已还原 {len(staged)} 个归档。")


def parse_gfd_header(data: bytes) -> dict:
    if len(data) < 84:
        return {"ok": False, "error": f"GFD 文件长度不足（{len(data)} 字节）"}
    if data[:4] != b"GFD\x00":
        return {"ok": False, "error": f"GFD 魔数无效：{data[:4].hex()}"}
    ver, unk1, typ, unk2, font_size, page_count, glyph_count = struct.unpack_from("<7I", data, 4)
    prefix_len = len(data) - glyph_count * 16
    if glyph_count == 0 or prefix_len < 60 or prefix_len > len(data):
        return {"ok": False, "error": f"GFD 字形表范围无效：GlyphCount={glyph_count}, Len={len(data)}"}

    tex_prefix = ""
    path_len = struct.unpack_from("<I", data, 56)[0]
    if 0 < path_len <= 260 and 60 + path_len < prefix_len and data[60 + path_len] == 0:
        raw_path = data[60:60 + path_len]
        if all(0x20 <= b <= 0x7E for b in raw_path):
            tex_prefix = raw_path.decode("ascii")
    if not tex_prefix:
        tail = data[32:prefix_len].decode("ascii", errors="ignore")
        matches = re.findall(r"ui\\00_font\\[^\x00]+", tail, flags=re.IGNORECASE)
        if matches:
            tex_prefix = matches[-1]
    return {
        "ok": True,
        "ver": ver,
        "unk1": unk1,
        "type": typ,
        "unk2": unk2,
        "font_size": font_size,
        "page_count": page_count,
        "glyph_count": glyph_count,
        "texture_prefix": tex_prefix,
    }


def parse_tex_header(data: bytes) -> dict:
    if len(data) < 20:
        return {"ok": False, "error": f"TEX 文件长度不足（{len(data)} 字节）"}
    if data[:4] != b"TEX\x00":
        return {"ok": False, "error": f"TEX 魔数无效：{data[:4].hex()}"}
    return {"ok": True, "length": len(data), "hdr20_hex": data[:20].hex()}


def client_fingerprint(game: Path) -> tuple[str, str]:
    ddo_exe = game / "DDO.exe"
    if ddo_exe.is_file():
        try:
            digest = sha256()
            with ddo_exe.open("rb") as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(chunk)
                ddo_info = f"存在 ({stream.tell()} 字节, SHA256={digest.hexdigest()})"
        except OSError as exc:
            ddo_info = f"存在 (读取失败: {exc})"
    else:
        ddo_info = "未找到"

    markers = []
    for name in ("DogmaRIsing_Launcher.exe", "DogmaRising_Launcher.exe", "ddo_launcher.exe"):
        if (game / name).is_file():
            markers.append(name)
    for dname in ("DogmaRising-TextBackup", "_zh_font_backup"):
        if (game / dname).is_dir():
            markers.append(dname + "/")
    return ddo_info, (", ".join(markers) if markers else "无")


def write_compat_report(
    preferred_path: Path | None,
    game: Path,
    mode_label: str,
    total_arcs: int,
    checked_arcs: int,
    missing_arcs: int,
    arcc_count: int,
    plain_count: int,
    compat_issues: list[str],
    archive_summaries: list[dict],
    blocked: bool,
) -> Path | None:
    candidates: list[Path] = []
    if preferred_path is not None:
        candidates.append(preferred_path)
    else:
        candidates.append(SCRIPT_DIR.parent / "rising_font_compat_report.txt")
    candidates.append(Path(tempfile.gettempdir()) / "rising_font_compat_report.txt")

    ddo_info, marker_info = client_fingerprint(game)
    conclusion = (
        "PASS 兼容（客户端字体结构与繁中字库包完全一致）"
        if not compat_issues
        else ("FAIL 不兼容（已拦截写入，未修改任何游戏文件）" if blocked else "WARN 不兼容（已使用 --force-incompatible 强行继续）")
    )
    lines = [
        "============================================================",
        "DDON 跨服繁中字库兼容性诊断报告",
        "============================================================",
        f"检测时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"运行模式：{mode_label}",
        f"客户端目录：{game}",
        f"字库 ZIP 来源：{_RESOLVED_ZIP_SOURCE}",
        f"DDO.exe 指纹：{ddo_info}",
        f"启动器/目录特征：{marker_info}",
        "",
        "--- 检查汇总 ---",
        f"清单归档总数：{total_arcs}",
        f"客户端实际存在：{checked_arcs}",
        f"客户端缺失：{missing_arcs}",
        f"加密 ARCC 归档数：{arcc_count}",
        f"未加密 ARC\\0 归档数：{plain_count}",
        f"发现兼容问题数：{len(compat_issues)}",
        f"最终结论：{conclusion}",
        "",
    ]
    if compat_issues:
        lines.append("--- 不兼容详情 ---")
        for idx, issue in enumerate(compat_issues, 1):
            lines.append(f"[{idx}] {issue}")
        lines.append("")
    lines.append("--- 逐归档检查明细 ---")
    for item in archive_summaries:
        lines.append(
            f"- {item['relative']} | 状态={item['status']} | 容器={item['container']} "
            f"| 成员={item['entry_count']} | 详情={item['detail']}"
        )

    payload = ("\n".join(lines) + "\n").encode("utf-8-sig")
    for candidate in candidates:
        try:
            full = candidate.expanduser().resolve()
            full.parent.mkdir(parents=True, exist_ok=True)
            atomic_write(full, payload)
            return full
        except (OSError, RuntimeError, ValueError):
            continue
    return None


def process_pack(game: Path, rom: Path, packs: dict[str, list[Font]], args) -> int:
    checked = mismatches = members = changes = 0
    arcc_count = plain_count = 0
    missing: list[str] = []
    pending: dict[str, tuple[str, dict[int, bytes]]] = {}
    compat_issues: list[str] = []
    archive_summaries: list[dict] = []

    with ExitStack() as stack:
        for relative, fonts in packs.items():
            path = confined(rom, relative)
            try:
                before = path.read_bytes()
            except FileNotFoundError:
                missing.append(relative)
                archive_summaries.append({
                    "relative": relative,
                    "status": "MISSING",
                    "container": "-",
                    "entry_count": "-",
                    "detail": "客户端不存在此归档",
                })
                continue
            checked += 1
            members += len(fonts)

            if args.verify:
                try:
                    archive = ArcArchive(before)
                    for font in fonts:
                        number = archive.find(font.name, font.ext_hash)
                        current = sha256(archive.read(number)).hexdigest()
                        matched = current == font.digest
                        mismatches += not matched
                        extra = "" if matched else f"，ZIP {font.digest}"
                        status = "匹配" if matched else "不匹配"
                        print(f"[{status}] {relative} / {font.destination}  {current}{extra}")
                except ValueError as exc:
                    raise ValueError(f"{relative}：{exc}") from exc
                continue

            try:
                archive = ArcArchive(before)
            except ValueError as exc:
                compat_issues.append(f"{relative}：归档解包失败：{exc}")
                archive_summaries.append({
                    "relative": relative,
                    "status": "FAIL",
                    "container": "INVALID",
                    "entry_count": "-",
                    "detail": str(exc),
                })
                continue

            container_label = f"ARCC v{archive.version}" if archive.encrypted else f"ARC\\0 v{archive.version}"
            if archive.encrypted:
                arcc_count += 1
            else:
                plain_count += 1

            arc_issues: list[str] = []
            arc_details: list[str] = []
            replacements: dict[int, bytes] = {}
            listed_fonts = False

            for font in fonts:
                number = archive.try_find(font.name, font.ext_hash)
                if number < 0:
                    reason = "存在重名成员" if number == -2 else "缺失目标字体成员"
                    issue = f"{relative}：{reason} {font.name}.{font.ext_hash:08X}"
                    if not listed_fonts:
                        font_list = archive.list_font_entries()
                        list_text = "; ".join(font_list) if font_list else "(无含 font 成员)"
                        issue = f"{issue}；归档内含 font 成员：{list_text}"
                        listed_fonts = True
                    arc_issues.append(issue)
                    continue

                try:
                    current_bytes = archive.read(number)
                except ValueError as exc:
                    arc_issues.append(f"{relative}：读取成员失败 {font.destination}：{exc}")
                    continue

                current_sha = sha256(current_bytes).hexdigest()
                if font.ext_hash == 0x2D462600:
                    patch_gfd = parse_gfd_header(font.data)
                    cur_gfd = parse_gfd_header(current_bytes)
                    if not patch_gfd["ok"]:
                        arc_issues.append(f"{relative}：补丁自身 GFD 头异常 ({font.destination})：{patch_gfd['error']}")
                    elif not cur_gfd["ok"]:
                        arc_issues.append(f"{relative}：客户端 GFD 解析失败 ({font.destination})：{cur_gfd['error']}")
                    else:
                        diffs = []
                        if cur_gfd["ver"] != patch_gfd["ver"]:
                            diffs.append(f"ver=0x{cur_gfd['ver']:08X}(预期0x{patch_gfd['ver']:08X})")
                        if cur_gfd["unk1"] != patch_gfd["unk1"]:
                            diffs.append(f"unk1={cur_gfd['unk1']}(预期{patch_gfd['unk1']})")
                        if cur_gfd["type"] != patch_gfd["type"]:
                            diffs.append(f"type={cur_gfd['type']}(预期{patch_gfd['type']})")
                        if cur_gfd["unk2"] != patch_gfd["unk2"]:
                            diffs.append(f"unk2={cur_gfd['unk2']}(预期{patch_gfd['unk2']})")
                        if cur_gfd["font_size"] != patch_gfd["font_size"]:
                            diffs.append(f"font_size={cur_gfd['font_size']}(预期{patch_gfd['font_size']})")
                        if cur_gfd["page_count"] != patch_gfd["page_count"]:
                            diffs.append(f"page_count={cur_gfd['page_count']}(预期{patch_gfd['page_count']})")
                        if cur_gfd["texture_prefix"].casefold() != patch_gfd["texture_prefix"].casefold():
                            diffs.append(f"tex_prefix={cur_gfd['texture_prefix']}(预期{patch_gfd['texture_prefix']})")
                        if diffs:
                            arc_issues.append(f"{relative}：GFD 头参数不兼容 ({font.destination})：{', '.join(diffs)}")
                        arc_details.append(f"GFD(size={cur_gfd['font_size']},pages={cur_gfd['page_count']},glyphs={cur_gfd['glyph_count']})")

                        for pg in range(1, patch_gfd["page_count"]):
                            comp_name = f"{font.name}_{pg:02d}_ID_HQ"
                            comp_idx = archive.try_find(comp_name, 0x241F5DEB)
                            if comp_idx < 0:
                                comp_reason = "重名" if comp_idx == -2 else "缺失"
                                arc_issues.append(f"{relative}：伴随字库贴图页 {comp_name} {comp_reason}")
                                continue
                            try:
                                comp_bytes = archive.read(comp_idx)
                                comp_sha = sha256(comp_bytes).hexdigest()
                                expected_comp = COMPANION_TEX_SHA256.get(comp_name.casefold())
                                if not expected_comp:
                                    arc_issues.append(f"{relative}：缺少伴随贴图基线记录 {comp_name}")
                                elif comp_sha != expected_comp:
                                    comp_tex = parse_tex_header(comp_bytes)
                                    comp_hdr = (
                                        f"len={comp_tex['length']},hdr20={comp_tex['hdr20_hex']}"
                                        if comp_tex["ok"]
                                        else f"err={comp_tex['error']}"
                                    )
                                    arc_issues.append(
                                        f"{relative}：伴随贴图 {comp_name} 与基线不一致（实际 SHA256={comp_sha} [{comp_hdr}]，预期={expected_comp}）"
                                    )
                            except ValueError as exc:
                                arc_issues.append(f"{relative}：读取伴随贴图 {comp_name} 失败：{exc}")
                elif font.ext_hash == 0x241F5DEB:
                    patch_tex = parse_tex_header(font.data)
                    cur_tex = parse_tex_header(current_bytes)
                    if not patch_tex["ok"]:
                        arc_issues.append(f"{relative}：补丁自身 TEX 头异常 ({font.destination})：{patch_tex['error']}")
                    elif not cur_tex["ok"]:
                        arc_issues.append(f"{relative}：客户端 TEX 解析失败 ({font.destination})：{cur_tex['error']}")
                    else:
                        tex_diffs = []
                        if cur_tex["hdr20_hex"] != patch_tex["hdr20_hex"]:
                            tex_diffs.append(f"hdr20={cur_tex['hdr20_hex']}(预期{patch_tex['hdr20_hex']})")
                        if cur_tex["length"] != patch_tex["length"]:
                            tex_diffs.append(f"len={cur_tex['length']}(预期{patch_tex['length']})")
                        if tex_diffs:
                            arc_issues.append(f"{relative}：TEX 头或长度不兼容 ({font.destination})：{', '.join(tex_diffs)}")
                        arc_details.append(f"TEX(len={cur_tex['length']})")

                if current_sha != font.digest:
                    replacements[number] = font.data

            compat_issues.extend(arc_issues)
            detail_str = (
                f"{len(arc_issues)} 项异常：{' | '.join(arc_issues)}"
                if arc_issues
                else (f"{', '.join(arc_details)}; 待替换 {len(replacements)} 项" if replacements else f"{', '.join(arc_details)}; 已是最新字库")
            )
            archive_summaries.append({
                "relative": relative,
                "status": "FAIL" if arc_issues else "PASS",
                "container": container_label,
                "entry_count": len(archive.entries),
                "detail": detail_str,
            })

            if replacements and (not arc_issues or args.force_incompatible):
                changes += len(replacements)
                if args.dry_run:
                    archive.rebuild(replacements)
                    print(f"[预演] {relative}  可替换 {len(replacements)} 个字体成员")
                else:
                    pending[relative] = (sha256(before).hexdigest(), replacements)
            elif not arc_issues:
                print(f"[已匹配] {relative}")

        if args.verify:
            summary = f"{checked}/{len(packs)} 个清单归档，{members} 个字体成员"
            print(f"校验 {summary}，匹配 {members - mismatches} 个，不匹配 {mismatches} 个。")
            return int(bool(mismatches))

        if missing:
            print(f"客户端未包含以下 {len(missing)} 个清单归档：")
            for relative in missing:
                print(f"  {relative}")
            if not args.allow_missing_archives:
                compat_issues.append(
                    f"客户端缺失 {len(missing)}/{len(packs)} 个清单归档（{', '.join(missing)}）；"
                    "请确认完整客户端或传入 --allow-missing-archives"
                )

        if not checked:
            compat_issues.append("客户端没有任何清单归档，请检查游戏目录")

        blocked_by_compat = bool(compat_issues and not args.force_incompatible)
        mode_label = "仅检测预演 (--dry-run)" if args.dry_run else "兼容性检查 + 注入"
        written_report = None
        if args.dry_run or compat_issues:
            written_report = write_compat_report(
                args.report,
                game,
                mode_label,
                len(packs),
                checked,
                len(missing),
                arcc_count,
                plain_count,
                compat_issues,
                archive_summaries,
                blocked_by_compat,
            )
            if written_report is None:
                print("无法写入兼容性诊断报告，请检查输出目录权限。", file=sys.stderr)

        if blocked_by_compat:
            print(
                f"\n兼容性检查未通过：已检查 {checked}/{len(packs)} 个归档，"
                f"发现 {len(compat_issues)} 项不兼容问题，已拦截写入，未修改任何游戏文件！"
            )
            for idx, issue in enumerate(compat_issues[:15], 1):
                print(f"  [不兼容 {idx}] {issue}")
            if len(compat_issues) > 15:
                print(f"  ... 其余 {len(compat_issues) - 15} 项请查看诊断报告")
            if written_report is not None:
                print(f"诊断报告：{written_report}")
            return 2

        if not checked:
            raise ValueError("客户端没有任何清单归档，请检查游戏目录")

        if compat_issues and args.force_incompatible:
            print(f"警告：已指定 --force-incompatible，忽略 {len(compat_issues)} 项兼容性报错继续处理可安全写入的归档。")
            if written_report is not None:
                print(f"诊断报告：{written_report}")
        elif args.dry_run and written_report is not None:
            print(f"兼容性检查通过，诊断报告已生成：{written_report}")
        if args.dry_run and written_report is None:
            return 1

        plans: list[PlannedArchive] = []
        for relative, (before_digest, replacements) in pending.items():
            path = confined(rom, relative)
            before = path.read_bytes()
            if sha256(before).hexdigest() != before_digest:
                raise ValueError(f"预演后归档已被其他进程修改，请重试：{path}")
            rebuilt = ArcArchive(before).rebuild(replacements)
            staged = stack.enter_context(staged_file(path, rebuilt))
            plans.append(PlannedArchive(relative, path, before_digest, staged))
        if plans:
            apply_plans(rom, game, plans)

    summary = f"{checked}/{len(packs)} 个清单归档，{members} 个字体成员"
    if args.dry_run:
        print(f"预演 {summary}，可替换 {changes} 个。")
    else:
        print(f"处理 {summary}，已替换 {changes} 个。")
    return 0


def is_revival(game: Path) -> bool:
    if os.path.lexists(game / "ddo_launcher.exe"):
        return True
    return any(
        re.search(r"(?<![a-z0-9])revival(?![a-z0-9])", part.casefold())
        or re.sub(r"[^a-z0-9]", "", part.casefold()).startswith(("ddonrevival", "ddorevival"))
        for part in game.parts
    )


def print_rising_order() -> None:
    print("\nR 服操作顺序")
    print("1. 打开 R 服启动器 Settings -> Translation -> Custom link，填入以下链接并应用文本。")
    print(GMD_URL)
    print("2. 文本应用完成后，运行本工具注入三套繁中字库。")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="为 Dogma Rising、LegacyDDON 等客户端注入三套繁中字库")
    parser.add_argument("--game-dir", type=Path, help="独立客户端目录")
    package = parser.add_mutually_exclusive_group()
    package.add_argument("--zip", type=Path, help="指定字库 ZIP，也支持包含字体的 zh-hant-pack.zip")
    package.add_argument("--download", action="store_true", help="下载仓库发布的字库 ZIP")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="只读预演")
    mode.add_argument("--verify", action="store_true", help="只读校验字体 SHA256")
    mode.add_argument("--restore", action="store_true", help="从首次备份还原全部归档")
    parser.add_argument("--allow-revival-dir", action="store_true", help="显式允许向检测到的 Revival 目录写入")
    parser.add_argument("--allow-missing-archives", action="store_true", help="允许客户端缺少部分清单归档（默认严格拦截）")
    parser.add_argument("--force-incompatible", action="store_true", help="忽略兼容性报错强行写入（危险，仅限排查）")
    parser.add_argument("--report", type=Path, help="指定兼容性诊断报告输出路径")
    args = parser.parse_args(argv)

    try:
        path = args.game_dir
        if path is None:
            entered = input("请拖入或输入 R 服独立客户端游戏文件夹（不要精确到 .exe 文件），然后按回车：").strip().strip('"')
            if not entered:
                raise ValueError("未输入客户端目录")
            path = Path(entered)
        game = path.expanduser().resolve(strict=True)
        if game.is_file():
            if (game.parent / "nativePC" / "rom").is_dir():
                print(f"提示：检测到输入的是文件，已自动定位到所在游戏文件夹：{game.parent}")
                game = game.parent
            else:
                raise ValueError(f"输入的是文件而不是游戏文件夹，请拖入整个游戏根目录（不要精确到 .exe 文件）：{game}")
        if not (args.dry_run or args.verify or args.allow_revival_dir) and is_revival(game):
            raise ValueError(
                f"检测到 Revival 目录，已拒绝写入：{game}。请使用独立客户端目录，"
                "或明确指定 --allow-revival-dir。"
            )
        rom = confined(game, "nativePC/rom")
        if not rom.is_dir():
            raise ValueError(f"找不到 nativePC/rom：{game}")
        if args.restore:
            restore(game, rom)
            return 0
        return process_pack(game, rom, load_pack(args), args)
    except (OSError, ValueError, RuntimeError, KeyError, TypeError, AttributeError, EOFError,
            zipfile.BadZipFile) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\n操作已中断。", file=sys.stderr)
        return 130
    finally:
        print_rising_order()


if __name__ == "__main__":
    sys.exit(main())
