# 米海軍の大型艦 | 第二次世界大戦

就役した代表艦を各級1点収録。艦名は米海軍史料（NHHC / DANFS）へのリンク。Enterprise は Yorktown 級 CV-6 で、CVN-65 とは別艦。ほかは級名と同名の代表艦。

右手系、Y 上、+Z 艦首、原点は中央水線。全長はゲーム用の目安。各ファイルは埋込 glTF 2.0、単一の固定メッシュで、船体・甲板・上構を含む。色別にマット材を分け、面法線は読込側で生成。

史料は名称・分類の照合に使用。特定時点の改装状態・塗装・構造物の形と配置は未考証。各艦の特徴は識別用に誇張し、内部や可動・運用機能は含まない。

このフォルダで `python3 generate.py` を実行して再生成し、`blender -b -t 1 --factory-startup --python-exit-code 1 -P generate.py` で読み込みを検証。

|代表艦|分類|ファイル|概算全長|デザイン上の特徴|
|---|---|---|---:|---|
|[Enterprise CV-6](https://www.history.navy.mil/research/histories/ship-histories/danfs/e/enterprise-cv-6-vii.html)|空母|[enterprise-cv-6.gltf](enterprise-cv-6.gltf)|250|細身の艦橋と濃紺の飛行甲板|
|[Essex CV-9](https://www.history.navy.mil/research/histories/ship-histories/danfs/e/essex-iv.html)|空母|[essex-cv-9.gltf](essex-cv-9.gltf)|270|幅広の甲板と左舷の張り出し|
|[Iowa BB-61](https://www.history.navy.mil/research/histories/ship-histories/danfs/i/iowa-iii.html)|戦艦|[iowa-bb-61.gltf](iowa-bb-61.gltf)|270|長い前甲板と背の高い艦橋|
|[North Carolina BB-55](https://www.history.navy.mil/research/histories/ship-histories/danfs/n/north-carolina-iii.html)|戦艦|[north-carolina-bb-55.gltf](north-carolina-bb-55.gltf)|220|離れた二本の煙突と段状艦橋|
