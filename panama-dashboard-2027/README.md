# Índices de vigor y humedad desde enero de 2020

Seis índices por celda, por píxel y por imagen en 28 territorios, con el motor de este repositorio.

**El EVI tiene control de calidad** desde enero de 2027 ([docs/evi-quality.md](../docs/evi-quality.md)). Cambia en 1.368 de 2.352 medias mensuales. El valor original se conserva siempre:

- `datos/celdas_historicas.csv.gz` y `datos/por_imagen/`: valores originales, sin tocar.
- `datos/evi_corregido.json`: original y corregido, por territorio, mes y celda.
- `datos/evi_cambios_mensuales.csv` y `datos/evi_control_por_ano.csv`: cuánto cambia cada mes y cada año.
- `datos/co2_cambios_por_evi.csv`: cuánto cambia la absorción de CO₂ por año.
- `datos/absorcion_diaria.json` usa el EVI corregido; `datos/absorcion_diaria_original.json`, el original.

La serie mensual por territorio, parcela y celda está en `data/history`, el archivo que leen las aplicaciones. Ahora empieza en enero de 2020. Diciembre de 2026 entrará cuando el motor lo cierre; mientras tanto está aquí como provisional.

Enero a noviembre de 2022 viene de una colección anterior: su NDVI es 0,0065 menor. Condiciones de uso: `LICENCIA-DATOS.md`. Cómo leer los datos: `consumo/`. Nada de esta carpeta cambia maestros, bases SQL ni programaciones.

**Relieve, dosel, suelo y aptitud de las 25 cooperativas.** Promedios por territorio en las parcelas de monitoreo. No trae datos declarados.

| Archivo | Bytes | SHA-256 |
|---|---:|---|
| LICENCIA-DATOS.md | 1.207 | `ec11407ab7adf903cf5d63157433d534b715da19f1a98cead670a0d7134202d2` |
| consumo/indices_mensuales.csv | 948.982 | `fa4dc73247012f2fd0d2789996a5e563a4d4dba2dcfcf1b983702c0786805861` |
| datos/absorcion_diaria.json | 406.822 | `41e1877fde284983858bc294955f20b462978d47481cf4efa52e9315b4752357` |
| datos/absorcion_diaria_original.json | 406.975 | `cde038df819ae9fb4fa27f27609c102c10a90ca557657c92686b8b70d7b3c45f` |
| datos/celdas_historicas.csv.gz | 6.198.931 | `7ee0eb7a3a5023aaa5b73fc93c1f18fa8b313546b869a34bc916295300398a8c` |
| datos/co2_cambios_por_evi.csv | 13.745 | `b2ce5baf173746cc6f07efe046648e5c26d8a37cf88f369275b46d07fa1a8d4f` |
| datos/co2_corregido.json | 55.253 | `10452f8f06ce0b269f1c53800c7f1db81a22bc7364fb429cdb04e8bed464db51` |
| datos/dosel_sv.json | 4.551 | `9ab3e2c4238e1b560216cf227ab172e58c42f0c679f4a474c39773baa5450f6b` |
| datos/estados_de_dato.md | 2.790 | `eb1b0cc404f12b720cb59a9e9987fc4081b7fd9644dd0574c5f75f26cd685e54` |
| datos/evi_alcance.json | 7.838 | `c7a5f96a98cb7cb12341679009755cf68892418f4283a9993d20bc74469386d5` |
| datos/evi_cambios_mensuales.csv | 174.021 | `8d3fd339e62ba47f813ae4db58ec5ba702aa444d75aafb8af6d8d73b7ad80326` |
| datos/evi_control_por_ano.csv | 16.328 | `39a177d041d0174a1ba2213148489fb069dee433c0fb31c8e2bb6b385ce26536` |
| datos/evi_corregido.json | 1.167.592 | `641185d29c042dc3dd28c385f7c09c51b6a5f6ea0b6ee8e2a30d5c2ce4ad2ad2` |
| datos/evi_efecto.json | 9.823 | `8cca850d7ad880e63442b44a94fd88698347822bfb2b256c4e7c2b7a91adc994` |
| datos/evi_observaciones_fuera_de_rango.csv | 56.272 | `28021bcda7481748ebea608ea0da77c74e9900e09064d82eb4e014e6176498da` |
| datos/evi_revision.csv | 45.063 | `aea07946c5a5ba90f8ea62f0c4a3f2a3c7524902ed932da9bf13025245aec624` |
| datos/evi_revision.json | 68.531 | `48b958497a287a278d6f09bf838daace33bcaa40f2f9f299360c9573ba980f2e` |
| datos/evi_revision.md | 15.469 | `0804fa3ab4d85193be3d424c9cc3014874707aee378475c5323e7898a7b3850e` |
| datos/evi_revision_pixeles.csv | 365.579 | `962f397253ee8c05cd5a723f019ff5dcc362a9c1905a43c40d50e584735f2440` |
| datos/gaez_sv.json | 5.405 | `1c47ef9ca0e31c80b9bb313796c198e7d25044792a5234094332cb9e6a29be47` |
| datos/imagenes_por_fecha.csv | 1.840.114 | `e90eb9e0600bcbd58a5d015d5f0fbf43d3617c2ca96a0758e6346e8db00b9bc8` |
| datos/integridad_fuente.json | 14.946 | `5d21d0a2b1a415b0df226d15c134aaa42a75aa597d50f75c60af23b1903fc1d6` |
| datos/integridad_historica.json | 4.360 | `0bffeabb2a5374f947fe4ce782e66837872b215bd43a1e02f3fff05e2a1b0e86` |
| datos/integridad_historica_archivos.csv | 412.173 | `d7a32b5f1c337df2dfa37ae30b88d67a3c5f6159a6c28a545f9459331f4b5373` |
| datos/pixeles_10m/PA-ANCON-01.npz | 40.204 | `fcb0235a4b1ee84968c20d4e29720dbe24c173e3938a68d0bfb67d46d58a5693` |
| datos/pixeles_10m/PA-BIOMUSEO-01.npz | 9.616 | `13f276e72d8abfa1283746c9c6b321edd552b7812fff628b885be8d69e33eaeb` |
| datos/pixeles_10m/PA-PNM-01.npz | 103.762 | `7c259e97a715b2141ca41e3a563a87d785e14b9e842438d0eb16af67099d5716` |
| datos/pixeles_10m/SV-01.npz | 109.774 | `882b361565dd2d2e4d14ce770ab922689183b46a0a1cd0d7b0ef82713a426d7d` |
| datos/pixeles_10m/SV-02.npz | 168.469 | `4df10cf067def32fce68263001467791c3147b937e60a6c8a8c765437422efc1` |
| datos/pixeles_10m/SV-03.npz | 427.210 | `f95ba0fdcd1898dfb33b518acf44b3c78502ffe020a48cae44b1cabd802dd440` |
| datos/pixeles_10m/SV-04.npz | 319.839 | `3a2768e6b3cdf78d7202eb257822d6bec9a8a7c6e399f537baf65b1495edcf7e` |
| datos/pixeles_10m/SV-05.npz | 1.021.219 | `d9f863dd13b858b94bd078039a9a4e288528a8effd7d662c545b04c82bbc9782` |
| datos/pixeles_10m/SV-06.npz | 161.873 | `4595241f6fcc693f2b7f49575ae98cde51f6f9722f3784c4d703183a4a29a41e` |
| datos/pixeles_10m/SV-07.npz | 4.277 | `280a4f313b292197b5b12670dcef5a0b83551a311294e79401279b32c1a1078e` |
| datos/pixeles_10m/SV-08.npz | 376.418 | `9b581f3f1c3fa66e6ffe9d222e2f01c9d5a82d649ef5f4d500e2b8c7f8aee5f6` |
| datos/pixeles_10m/SV-09.npz | 47.565 | `a090455686a09ae133f24e2875ab5a4446e0daf8a686463f94e915b61ba1a1b2` |
| datos/pixeles_10m/SV-10.npz | 54.524 | `1d30f99524fb1ebe7928b021c46b975ecc927535c9ae86445cd4143622120205` |
| datos/pixeles_10m/SV-11.npz | 78.473 | `ac42e6ac48828fb58cdb8d7297e2ec06b097570082de314d6a4662dc3ffa859b` |
| datos/pixeles_10m/SV-12.npz | 18.061 | `530e47bdd2b3c41ae5d2840e14db896775e81e62ba5ee641e805c80472fc166f` |
| datos/pixeles_10m/SV-13.npz | 11.751 | `1b589cea7bb52809cfb74e061d4be8131ae5311ac3edd47f7a12d4f3ea670ed6` |
| datos/pixeles_10m/SV-14.npz | 69.223 | `ddf397688dab7a728b346792be17cf023016f2041a89c86c977b3e4d7a5fed81` |
| datos/pixeles_10m/SV-15.npz | 332.865 | `c8cf90e1e577faa28ebb6737c1db30e06eb4d12c4cf86470482f4c42222429fa` |
| datos/pixeles_10m/SV-16.npz | 31.335 | `d5a0311fcb82ba82637724aa96401dbf87462a5b931cbba4b557d1d70b0213f5` |
| datos/pixeles_10m/SV-17.npz | 56.380 | `2d46f5ea8f750a318aa13abc9b9050cdffb72b789d08e2e60feca6cca6bc45cf` |
| datos/pixeles_10m/SV-18.npz | 211.205 | `8de2dfc92d1954922d3b21a96b25e162c7a37a79bff1c96a169389cd908137b0` |
| datos/pixeles_10m/SV-19.npz | 34.089 | `f6b0c47c5e6e2f308566d345094c7d60c327d84b92ae22ee6f5daa5c52330ba5` |
| datos/pixeles_10m/SV-20.npz | 25.944 | `9beffe69ebe9d0d762544d04e216a11b7aee3537c2535dcce066a5e76cc33f58` |
| datos/pixeles_10m/SV-21.npz | 20.174 | `3edb0f8a4c4690c38e9654dc320f5588ed79e9dc5a7d530968933f886632b074` |
| datos/pixeles_10m/SV-22.npz | 2.922 | `28ca386f5db071cc8a4e19370c529a02f44d5338dbb79fbe0e751f1ab2686571` |
| datos/pixeles_10m/SV-23.npz | 42.958 | `fa6bf124cb3b277f25ea2c350689b0c614d2702ae1a4492c901dc2ffd86da953` |
| datos/pixeles_10m/SV-24.npz | 8.319 | `e1b8d04c2e7db80d06c01258df8dbc1578c0512703e04042bcc4c836d9438a83` |
| datos/pixeles_10m/SV-25.npz | 2.004 | `6cfba479e5330c324935f8bfda98900b30762fc808d38c6f9e6be074b74af4dc` |
| datos/pixeles_10m/indice.json | 2.510 | `94c8b359b8c344d2c4ae8eeaeadff554c5ffc144ae80b9511e534ea60e7c3330` |
| datos/por_imagen/celdas_por_imagen_PA-ANCON-01.csv.gz | 702.482 | `a0998a2e977c6480ca4a513dd6edd9cf6756c6339c48f9db26d9d5886c1e55b1` |
| datos/por_imagen/celdas_por_imagen_PA-BIOMUSEO-01.csv.gz | 91.107 | `f0966db92f2701d851366da5ae960a471bec793013118ebdd961d9dda95ce681` |
| datos/por_imagen/celdas_por_imagen_PA-PNM-01.csv.gz | 1.592.457 | `5e780825e11235791af101c850c4fa8d6a0d9b9a302c617bb4e4429ccd9aca84` |
| datos/por_imagen/celdas_por_imagen_SV-01.csv.gz | 3.261.239 | `de6a4b32ecce665557005f49cf9b6050a5d50b541e62fd40b5c8237c8340fb79` |
| datos/por_imagen/celdas_por_imagen_SV-02.csv.gz | 4.703.132 | `3e810e6870d100b0413bcdfca5cc430d608b84d0dd36092c361b675f242d7024` |
| datos/por_imagen/celdas_por_imagen_SV-03_2020.csv.gz | 1.552.558 | `d6fcaa675aa7f296ec11583c5c365998c84d4f3e47b1c44cd50406fd279bc2be` |
| datos/por_imagen/celdas_por_imagen_SV-03_2021.csv.gz | 1.636.032 | `0f0b2eba7f35aee39a2095c0a53ac1d913985c143647e5c6ceae07acce0e685c` |
| datos/por_imagen/celdas_por_imagen_SV-03_2022.csv.gz | 1.516.884 | `10373ea5589da297e5ecb78537eea3a559261330c955029440b4c8714289fc30` |
| datos/por_imagen/celdas_por_imagen_SV-03_2023.csv.gz | 1.540.811 | `cc5e18dc4b1101d0d31b965d03e2c885063332f76eb21c40764b7e65fd5c1228` |
| datos/por_imagen/celdas_por_imagen_SV-03_2024.csv.gz | 1.501.763 | `9884355d4105604bc9eeaf84b7cf10dba570882f5caeed725cbf260803f52a49` |
| datos/por_imagen/celdas_por_imagen_SV-03_2025.csv.gz | 1.848.444 | `9ddeaed30eb460521bbd5258c199ebe87e51b826e6b8a696a451685a68acd79f` |
| datos/por_imagen/celdas_por_imagen_SV-03_2026.csv.gz | 2.030.661 | `c9cf70a38bf64983f6568d81f4806df27b2d1853f280b77f3033309df2647d0b` |
| datos/por_imagen/celdas_por_imagen_SV-04_2020.csv.gz | 1.109.889 | `730213c33e87a414eb9fed1db8c93f7102206bb9245feeb6b714be8ece20c826` |
| datos/por_imagen/celdas_por_imagen_SV-04_2021.csv.gz | 1.151.047 | `8737c22001a2320374cd7c5f6a0afc8c17a0d91202f0b9dc699c25a67cbdf2af` |
| datos/por_imagen/celdas_por_imagen_SV-04_2022.csv.gz | 1.083.538 | `1b9706d95db9bbccf935f9d9341ee5b5d6f463a9a6b47d072d7df49d2f270281` |
| datos/por_imagen/celdas_por_imagen_SV-04_2023.csv.gz | 1.189.602 | `3b134ebc257701a3d849e2b23aba8aecc053ad714f1c58e25f3e8a0be994d94c` |
| datos/por_imagen/celdas_por_imagen_SV-04_2024.csv.gz | 1.046.789 | `a20c145af298857fba3fef8140670b1506e4a3ce845f664479212b11d6c1c6c2` |
| datos/por_imagen/celdas_por_imagen_SV-04_2025.csv.gz | 1.386.345 | `c8c03330e9a9d6e5fb7f70ac80c9346a004ad2dcf252321a637a3fc268a51da0` |
| datos/por_imagen/celdas_por_imagen_SV-04_2026.csv.gz | 1.473.618 | `156bc6e2041bb28afdbedee8d947f94051e497d4d5d2acfa9bc377f04272a6a5` |
| datos/por_imagen/celdas_por_imagen_SV-05_2020.csv.gz | 2.044.030 | `51d8cd2b8d725c0cc1bc9ab4a4c20e7c99cb1cfc5921aa0b51272f9d9c62f20c` |
| datos/por_imagen/celdas_por_imagen_SV-05_2021.csv.gz | 2.046.550 | `54e667cbf79c6401c8d3e4b8e41ca64da4827e4998d2d7b848537e45a1b2dd67` |
| datos/por_imagen/celdas_por_imagen_SV-05_2022.csv.gz | 1.913.523 | `f5160d6dc566369696b014c5e245029e88b7a5f26ac81a4d1928f8d38040c838` |
| datos/por_imagen/celdas_por_imagen_SV-05_2023.csv.gz | 2.091.985 | `a9d5ab1080d6d50720e304b911e39f340d9847c5f63a4df8a03487d1e17a346b` |
| datos/por_imagen/celdas_por_imagen_SV-05_2024.csv.gz | 2.017.527 | `6939f61ac01fc52d24cd95c8c352ab4bf86d03d7a4f9f6ef9d1f187bc75e2e56` |
| datos/por_imagen/celdas_por_imagen_SV-05_2025.csv.gz | 2.451.937 | `b64c087b453c9ec12431889a6e59955c4c9ed701bd9e58ddfca076443e026893` |
| datos/por_imagen/celdas_por_imagen_SV-05_2026.csv.gz | 2.424.998 | `d353a71e07939771681514e4b80fd6b677a36abab940d844787864e826393d06` |
| datos/por_imagen/celdas_por_imagen_SV-06.csv.gz | 3.532.439 | `f6976f338b1d04ab42c102fc41e7a6e970486b0fb22d42f9a5de299d703041e7` |
| datos/por_imagen/celdas_por_imagen_SV-07.csv.gz | 91.199 | `517b81ab483620a839249db211cca7544397219e18c773a57fec47ed8b3df634` |
| datos/por_imagen/celdas_por_imagen_SV-08_2020.csv.gz | 878.093 | `26c19966b0cd51bd65d4103ef64924db77504f5eefa7c2d61fedadbdbb2325d0` |
| datos/por_imagen/celdas_por_imagen_SV-08_2021.csv.gz | 909.837 | `4c19367ef8645281dec71c3edf8655ae64781185258cffea6b6001974ff5d42c` |
| datos/por_imagen/celdas_por_imagen_SV-08_2022.csv.gz | 816.318 | `5aa2036f7e2709a337c51274c1ed4f3c53fa0fd1b498a815436c7bd057e6e8d3` |
| datos/por_imagen/celdas_por_imagen_SV-08_2023.csv.gz | 908.415 | `d1ea82765639c51b6ad506870a1479a1e48688fa71b2c30e5dfeefcbbaa6381e` |
| datos/por_imagen/celdas_por_imagen_SV-08_2024.csv.gz | 880.911 | `d9a75014421321a97a4c6b5a15abb4ec71ce937aeea24d6ecd299a6c1351fa18` |
| datos/por_imagen/celdas_por_imagen_SV-08_2025.csv.gz | 1.068.231 | `f525e099eebd72d45ae55824e90e499e47d255f87d6137f24fd7c5a6b4b7d28d` |
| datos/por_imagen/celdas_por_imagen_SV-08_2026.csv.gz | 1.079.799 | `cede74c33a2d57f52dc0a73bb85210221f65b92929e78bd9b7ba298a8c6f8467` |
| datos/por_imagen/celdas_por_imagen_SV-09.csv.gz | 730.002 | `57c6ab107f0cdc67ac9b5147095a546e38946dd19fa7a64d0b1b8bed13d4056f` |
| datos/por_imagen/celdas_por_imagen_SV-10.csv.gz | 842.922 | `40416facd6df2d7c31b3e484397f27d31aa46de86a6e5a8f48c66349a22acb2f` |
| datos/por_imagen/celdas_por_imagen_SV-11.csv.gz | 1.191.701 | `838621f64aa48c17fe293df8da2099331e17f335bfd94c24519171e67ccf3112` |
| datos/por_imagen/celdas_por_imagen_SV-12.csv.gz | 273.452 | `8b6116ed7dd374cf03c43d91b538e9e81872f42d8481b6750ad19eccf896d111` |
| datos/por_imagen/celdas_por_imagen_SV-13.csv.gz | 184.003 | `a35ed6df16882dc5c2fdcb617b8f474bc8a40a075e92e193dd5f640a3cab9869` |
| datos/por_imagen/celdas_por_imagen_SV-14.csv.gz | 1.042.330 | `c304ab03de7f5fac9bfde421ea469db3c53814e90b8a59ecab11199485ed918e` |
| datos/por_imagen/celdas_por_imagen_SV-15_2020.csv.gz | 1.204.193 | `fc99c46d7ad64acab239b59ba80652929e74e3f2245411e3c5dedc0412ebea90` |
| datos/por_imagen/celdas_por_imagen_SV-15_2021.csv.gz | 1.279.084 | `3f1fd9e85c1d567e6a78d516d97b65cc2c34e0e31fef0c2f874aab9cad53988a` |
| datos/por_imagen/celdas_por_imagen_SV-15_2022.csv.gz | 1.171.964 | `2f37414cd29d6454d54a4382cc2a520335d82759d7947d689d7a8e748d0fbaa9` |
| datos/por_imagen/celdas_por_imagen_SV-15_2023.csv.gz | 1.252.859 | `93c02e420d4d35808e176a502c55d7de142961f76a364fe77797554fb3923040` |
| datos/por_imagen/celdas_por_imagen_SV-15_2024.csv.gz | 1.183.900 | `dbd32a97c49d3269462b0a6fb2de9647474705e0590e387cd1003e8b258d81b0` |
| datos/por_imagen/celdas_por_imagen_SV-15_2025.csv.gz | 1.419.109 | `b009db8347295c8d289c99a01427ad66040df7253dd5df7a54b9fe2a0deea412` |
| datos/por_imagen/celdas_por_imagen_SV-15_2026.csv.gz | 1.564.386 | `147a03f0af986ba1f1308330ea7955eefcb791d3fa99211805ce5dc1207907dc` |
| datos/por_imagen/celdas_por_imagen_SV-16.csv.gz | 515.246 | `6b6f628327f606e895f4ac6238a30fb4a1bbbfff20e0bdf120bd1e96d08fb495` |
| datos/por_imagen/celdas_por_imagen_SV-17.csv.gz | 1.232.709 | `70f84f5cc29f68f1e830301c2ff2285255cef42d6aa8b93003b393ff8025f9fe` |
| datos/por_imagen/celdas_por_imagen_SV-18.csv.gz | 1.935.007 | `38e52248fc2ff132492eb8e6729d51a769ef622251c1c1fb416bd2bd83faf197` |
| datos/por_imagen/celdas_por_imagen_SV-19.csv.gz | 511.283 | `c99b128beb08a3141971a064ed67dfb2d8fccc85a690ba6dbc9ccf0a86a421f7` |
| datos/por_imagen/celdas_por_imagen_SV-20.csv.gz | 134.688 | `3c0dc3f1e01f71301b81c6b5f8e4064ed7b5bc19ef2975a9e448a6faf62587d7` |
| datos/por_imagen/celdas_por_imagen_SV-21.csv.gz | 298.840 | `cd9aead842f87c11ddd2c902184441b042c8a6983aebef04bdd2976511840515` |
| datos/por_imagen/celdas_por_imagen_SV-22.csv.gz | 45.081 | `eb8893fec52263f789416adb0b4f02d4671d487441dc86709ec3cfe4c2ea93ac` |
| datos/por_imagen/celdas_por_imagen_SV-23.csv.gz | 398.273 | `5aad62663192205713b726cadcef5ec07357ec89c0d9964bef83494203e871a5` |
| datos/por_imagen/celdas_por_imagen_SV-24.csv.gz | 140.419 | `1d8ad67df8885fc0ae5573d0de97bec1bc7aaccb8ee8f29edf2417b44274d217` |
| datos/por_imagen/celdas_por_imagen_SV-25.csv.gz | 27.288 | `8978e2598afed448de87c74fab671d0c5b8f0fee3e42461a137a90a6c001f049` |
| datos/relieve_sv.json | 2.957 | `54f10b78f8e9f9419f83032b08104a9b8134876ceeaecb20b0968d6297a2449e` |
| datos/suelo_parcelas.json | 15.498 | `678e22cf0399121f5052b900fd182d0d3691253c234b7b8227b387e282e88992` |
| datos/teselas_s2.json | 678 | `ae030f5c918f8862a22f3e5a96b58ab0bb4f6203cf6ecf838d9b632bf6937829` |
| programas/absorcion_diaria.py | 5.631 | `6c5a8e630e523d264839c1fcf05578ce7b0dd4faae95cba985bf20702679d089` |
| programas/celdas_csv.py | 1.224 | `fd9210dac197837cbf63d3f11f00ce43fb593d618fbaeb0258abfaea0adf7aff` |
| programas/celdas_fecha.py | 2.359 | `306f4d2df2c038f9d7b212298f7b431bfe75444be8f2cd63a723b3abb02dbf49` |
| programas/celdas_hist.py | 3.352 | `0fb4687a30ff5b21086ed523bc1f043074e506a02f538e79e6495c85d383410c` |
| programas/celdas_s2.py | 2.758 | `9974be88e909122a4feda34904440a67afee10aeef8b95d1b347106e09325932` |
| programas/celdas_s2_2022.py | 2.241 | `82529e3d13bce988207dbf1c18231f28f58a50ab8cf14690edd18345232d637b` |
| programas/certifica_fuente.py | 2.303 | `77a96f81e7bdbed108d4c838b6b64e19f3bcd9f18998b083c05081dddce9d3c2` |
| programas/certifica_historia.py | 4.435 | `3654e1d936a5969cf0fec4339dd8678ff83837a454ba23aa9fdc0751ef00f3c4` |
| programas/co2_corregido.py | 4.350 | `380b350912555377b6f6dff6778327a398d4a10862e8e989d56b5e64c375cdb5` |
| programas/evi_alcance.py | 2.895 | `8274625c8631bac47cd425c1a0cf14c7d7d0a6e71ef5ec24bddcb3e4805d5381` |
| programas/evi_calidad_px.py | 6.331 | `6c90149c0bbc4ac43e4191231ab799ce017c1cb411e8381614b62b7de71d4b69` |
| programas/evi_diferencias.py | 5.310 | `ec7b0ab9105383affb5006db1288375f4e8cbf29ca92a7cafc612b0de56c0a26` |
| programas/evi_efecto.py | 2.974 | `ab07afcfaf707667a65cf653ed691548593c0e9ae92641d28ea24bf434c28ce9` |
| programas/evi_informe.py | 5.739 | `e85cd3e85dc78010490a95a4c7552a832c219ccee0bc43335fc1c80f5a0ce75c` |
| programas/evi_recalcula.py | 2.714 | `a150ae13a87dc3aa1a7b333b6c46d384c3e73e6017dc51e22b5f225aa3b19576` |
| programas/evi_revision.py | 7.667 | `d29973542cdc532ab38214beb2b1683ed1279aadd58494bb9316ecc52d4de06e` |
| programas/gaez_sv.py | 2.552 | `4a9af6e36d1417c5582163912f4a21d6e633667feb3e655c6db7da180ab1a8f6` |
| programas/historial_main.py | 1.368 | `023e6239b82d7694a7ba02b47ed51846c54910a6300196a89310057ddd0cfc89` |
| programas/historial_nativo.py | 1.492 | `153fa382ca43299f21fe916aec946675b58302796a90199a460a687b4d5a996f` |
| programas/observaciones_s2.py | 1.880 | `6acf9c06b171f2e08e92f630edcbb1ea1442d067c5efcdffb1e0c333ca76ca90` |
| programas/suelo_y_especies.py | 10.124 | `3d5c3a436d3ff22f30c18c05b46e1c76de9af599e986ad656293d8b19fc60894` |
| verificacion/README.md | 720 | `23312dd8bde108a37c543e7ea2ba3522ef8e75768340ae93825dfc38d7136ede` |
| verificacion/consumo.py | 9.728 | `96ee18281428d47a91847fb8c57e9d60abc5539c299a9195c3ca64c9b39462a7` |
| verificacion/desde_github.py | 3.613 | `516ca8128f9e0a4c4295585f862aa1d47b28a07896c42d7f2f9de0a8757ac8fb` |
| verificacion/fuentes_y_restricciones.md | 31.918 | `8eb72cd0b18a12e693901f620876f11e4925e57c0f3dc201524aa5187f5aa35c` |
| verificacion/integracion_motores.json | 4.544 | `1db305a6609be687eae842e8f46c82a8c2fb899a0056a761c66f204d8264c2e6` |
| verificacion/integracion_tablero.json | 3.959 | `5abc7cb63ba071fd25e7ca6e50002eac55c8db532a45c9d9074b59a8f9af1771` |
| verificacion/integridad_historica.md | 3.370 | `ff1065ce5e5cb9f6b15d43105ad9958cdf324d9a66a827696a4335ece809ce33` |
