# 第2弾・静的小道具 5点

Y上、前方+Zの自己完結型glTF 2.0。各1ノード、独自配色と架空の比率によるゲーム用の抽象表現。内部構造や可動機能はありません。

| ファイル | 三角形 | 数値検査・Blender 4.3.2 読み込み |
|---|---:|---|
| [type20-rifle.gltf](type20-rifle.gltf) | 340 | 合格 |
| [type64-rifle.gltf](type64-rifle.gltf) | 340 | 合格 |
| [type89-rifle.gltf](type89-rifle.gltf) | 364 | 合格 |
| [type62-mg.gltf](type62-mg.gltf) | 376 | 合格 |
| [type74-mg.gltf](type74-mg.gltf) | 332 | 合格 |

Python 3 と NumPy で `python generate_type20-rifle.py` を実行すると、上記ファイルを再生成してバッファ長、アクセサ範囲、有限値、インデックス、非退化、面の向きと法線、外形範囲を検査します。Blenderの読み込みと三角形数は別途確認済みです。
