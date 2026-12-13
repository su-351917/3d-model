# Wave 2 · 静的なゲーム用小道具4点

ゲーム用の比率と配色で作ったオリジナルの外観です。Y上、前方+Z、各1ノード、1メッシュの自己完結型 glTF 2.0。先端は閉じ、内部構造、照準機能、可動部、アニメーションはありません。

| モデル | ファイル | 三角形数 | データ検査 | Blender 4.3.2 読込 |
|---|---|---:|---|---|
| AS Val | [as-val.gltf](as-val.gltf) | 476 | 合格 | 合格 |
| VSS | [vss.gltf](vss.gltf) | 516 | 合格 | 合格 |
| AN-94 | [an94.gltf](../../russia/small-arms/an94.gltf) | 416 | 合格 | 合格 |
| StG 44 | [stg44.gltf](../../germany/small-arms/stg44.gltf) | 432 | 合格 | 合格 |

Python 3 と NumPy を使用。リポジトリのルートで `python assets/ussr/small-arms/generate_as_val.py` を実行すると上表の4ファイルを再生成し、埋込バッファ長、ビュー範囲、アクセサの個数と最小最大値、有限値、インデックス、面積、法線と頂点順、外形範囲を検査します。Blender では別途各ファイルを読み込み、オブジェクト数・三角形数・外形範囲を照合しました。
