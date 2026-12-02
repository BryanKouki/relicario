# Features: Relicário × Google Photos and Google Drive

**[English](#english)** · **[Português (Brasil)](#português-brasil)**

---

## English

Each row says whether Relicário has the feature and where it is checked.

**Legend:**
- ✅ has it;
- ◐ has part of it;
- ❌ does not have it;
- 🚫 does not have it on purpose.

**Where it is checked:**
- `test_*`: automated test in `tests/` (`python -m unittest`);
- *browser*: checked on screen, going through the app.

### Photos

| Feature | Relicário | Check |
|---|---|---|
| Phone backup | ◐ Over USB cable or over the network (upload photos). It does not run on its own in the background | `test_core`, `test_incremental`, `test_api.test_backup_and_send_with_conflicts` |
| No duplicates | ✅ The same content never gets in twice | `test_core.test_backup_dedup_and_rerun`, `test_api.test_photo_flow` |
| Timeline by day | ✅ | *browser* |
| Viewer with zoom and shortcuts | ✅ | *browser* |
| Details (camera, exposure, MP, location, map) | ✅ | `test_core`, `test_formats`, *browser* |
| Edit date, location and description | ✅ Without changing the original file | `test_core.test_collections`, `test_api.test_photo_flow` |
| Search by name, date, month, camera, place, description | ✅ | `test_api.test_photo_flow` |
| Search by a person's name | ✅ | `test_features.test_people` |
| Search by content ("beach", "dog") | ❌ The model can be downloaded; search does not exist yet | – |
| People: group faces, name, merge, hide | ✅ AI only on the computer | `test_features.test_people`, `test_faces` |
| Places (map with thumbnails) | ✅ | `test_features.test_collections`, *browser* |
| Albums: create, rename, delete, sort, add, remove | ✅ | `test_api.test_photo_flow`, `test_core.test_collections` |
| Shared albums | ❌ | – |
| Favorites | ✅ | `test_api.test_photo_flow` |
| Videos | ✅ | `test_features.test_collections` |
| Screenshots and screen recordings | ✅ By name (JPG and PNG) and by PNG without a camera | `test_features.test_collections`, `test_formats.test_png_screenshot` |
| Recently added (by arrival date) | ✅ | `test_features.test_collections` |
| Archive | ✅ | `test_api.test_photo_flow` |
| Locked folder with PIN | ✅ Hidden everywhere: list, thumbnail, map, people | `test_api.test_locked_folder`, `test_features` |
| Trash and restore | ✅ | `test_api.test_photo_flow`, `test_features.test_trash_split_between_apps` |
| Trash empties itself after 60 days | 🚫 Only you delete it, in Explorer | – |
| "On this day" (memories) | ✅ | *browser* |
| Slideshow with photos, videos and music | ✅ | *browser* |
| Save the slideshow as a video | ✅ WebM 1920×1080 in Drive | *browser* |
| Collages and animations | ❌ | – |
| Edit the image (rotate, crop, filters) | ❌ | – |
| Cleanup suggestions (similar, blurry, screenshots) | ✅ Only suggests | `test_core.test_ai` |
| Download the original | ✅ | `test_api.test_head_and_range` |
| Upload photos from the browser or the phone app | ✅ | `test_api.test_photo_flow` |
| Put photos back on the device (same folder and name) | ✅ | `test_core.test_restore_exactly_where_it_was` |
| Free up space by deleting from the phone | 🚫 Relicário never deletes anything from the device | – |
| Share link and partner sharing | ❌ There is network access with a password | `test_api.test_remote_access` |
| HEIC, RAW, PNG, MP4, MOV, broken files | ✅ | `test_formats` |

### Drive

| Feature | Relicário | Check |
|---|---|---|
| Folders: create, rename, move | ✅ | `test_api.test_drive`, `test_features.test_drive_basics` |
| Upload files (button and drag) | ✅ Never overwrites | `test_api.test_drive`, *browser* |
| Upload a whole folder | ❌ | – |
| Download a file | ✅ | `test_features.test_drive_basics` |
| Download a folder as .zip | ❌ | – |
| Make a copy | ❌ | – |
| Starred (file and folder) | ✅ | `test_api.test_drive`, `test_features.test_drive_basics` |
| Recent | ✅ | `test_api.test_drive`, `test_features.test_drive_basics` |
| Search by name | ✅ | `test_api.test_drive` |
| Search inside content | ❌ | – |
| Preview of image, video, audio, PDF and text | ✅ HTML without running scripts | `test_api.test_drive`, *browser* |
| Preview of Word, Excel and PowerPoint | ❌ Opens in the Windows app | – |
| File versions | ◐ The previous version goes to the Trash when phones are synced | `test_core.test_two_phones_keep_newest` |
| Trash and restore | ✅ | `test_api.test_drive`, `test_features.test_trash_split_between_apps` |
| Sort by name, date and size | ◐ Name only (folders first) | – |
| Grid view | ❌ List only | – |
| Details panel | ❌ | – |
| Used and free space | ✅ | *browser* |
| Sharing | ❌ | – |
| Phone files (Documents, Download, WhatsApp) | ✅ The newest version stays | `test_core`, `test_incremental` |

### Both

| Feature | Relicário | Check |
|---|---|---|
| Home screen choosing between Photos and Drive | ✅ Each with its own menu, search, trash and color | *browser* |
| Separate devices that can be combined | ✅ | `test_core.test_devices_are_separate_then_combined`, `test_api.test_combine_devices` |
| Phone app | ✅ PWA | `test_api.test_remote_access` |
| Network access with HTTPS and password | ✅ | `test_api.test_remote_access` |
| Português, English and Español | ✅ | *browser* |
| Protection against disconnection mid-copy | ✅ | `test_incremental.test_disconnect_mid_copy_is_not_kept`, `test_core.test_card_removed_during_backup_and_send` |

---

## Português (Brasil)

Cada linha diz se o Relicário faz a função e onde ela é verificada.

**Legenda:**
- ✅ faz;
- ◐ faz em parte;
- ❌ não faz;
- 🚫 não faz de propósito.

**Onde está a verificação:**
- `test_*`: teste automático em `tests/` (`python -m unittest`);
- *navegador*: conferido na tela, percorrendo o app.

### Fotos

| Função | Relicário | Verificação |
|---|---|---|
| Backup do celular | ◐ Pelo cabo USB ou pela rede (enviar fotos). Não roda sozinho em segundo plano | `test_core`, `test_incremental`, `test_api.test_backup_and_send_with_conflicts` |
| Sem duplicatas | ✅ O mesmo conteúdo nunca entra duas vezes | `test_core.test_backup_dedup_and_rerun`, `test_api.test_photo_flow` |
| Linha do tempo por dia | ✅ | *navegador* |
| Visualizador com zoom e atalhos | ✅ | *navegador* |
| Detalhes (câmera, exposição, MP, local, mapa) | ✅ | `test_core`, `test_formats`, *navegador* |
| Editar data, local e descrição | ✅ Sem alterar o arquivo original | `test_core.test_collections`, `test_api.test_photo_flow` |
| Busca por nome, data, mês, câmera, lugar, descrição | ✅ | `test_api.test_photo_flow` |
| Busca pelo nome de uma pessoa | ✅ | `test_features.test_people` |
| Busca pelo conteúdo ("praia", "cachorro") | ❌ O modelo pode ser baixado; a busca ainda não existe | – |
| Pessoas: agrupar rostos, dar nome, juntar, ocultar | ✅ IA só no computador | `test_features.test_people`, `test_faces` |
| Lugares (mapa com miniaturas) | ✅ | `test_features.test_collections`, *navegador* |
| Álbuns: criar, renomear, excluir, ordenar, adicionar, tirar | ✅ | `test_api.test_photo_flow`, `test_core.test_collections` |
| Álbuns compartilhados | ❌ | – |
| Favoritos | ✅ | `test_api.test_photo_flow` |
| Vídeos | ✅ | `test_features.test_collections` |
| Capturas de tela e gravações | ✅ Pelo nome (JPG e PNG) e por PNG sem câmera | `test_features.test_collections`, `test_formats.test_png_screenshot` |
| Mais recentes (pela data em que chegou) | ✅ | `test_features.test_collections` |
| Arquivo | ✅ | `test_api.test_photo_flow` |
| Pasta trancada com PIN | ✅ Some de tudo: lista, miniatura, mapa, pessoas | `test_api.test_locked_folder`, `test_features` |
| Lixeira e restaurar | ✅ | `test_api.test_photo_flow`, `test_features.test_trash_split_between_apps` |
| Lixeira apaga sozinha depois de 60 dias | 🚫 Só você apaga, pelo Explorer | – |
| "Neste dia" (memórias) | ✅ | *navegador* |
| Apresentação com fotos, vídeos e música | ✅ | *navegador* |
| Salvar a apresentação como vídeo | ✅ WebM 1920×1080 no Drive | *navegador* |
| Colagens e animações | ❌ | – |
| Editar a imagem (girar, cortar, filtros) | ❌ | – |
| Sugestões de limpeza (parecidas, tremidas, capturas) | ✅ Só sugere | `test_core.test_ai` |
| Baixar o original | ✅ | `test_api.test_head_and_range` |
| Enviar fotos pelo navegador ou pelo app do celular | ✅ | `test_api.test_photo_flow` |
| Voltar fotos para o aparelho (mesma pasta e nome) | ✅ | `test_core.test_restore_exactly_where_it_was` |
| Liberar espaço apagando do celular | 🚫 O Relicário nunca apaga nada do aparelho | – |
| Compartilhar link e compartilhamento com parceiro | ❌ Há acesso pela rede com senha | `test_api.test_remote_access` |
| HEIC, RAW, PNG, MP4, MOV, arquivo quebrado | ✅ | `test_formats` |

### Drive

| Função | Relicário | Verificação |
|---|---|---|
| Pastas: criar, renomear, mover | ✅ | `test_api.test_drive`, `test_features.test_drive_basics` |
| Enviar arquivos (botão e arrastar) | ✅ Nunca sobrescreve | `test_api.test_drive`, *navegador* |
| Enviar uma pasta inteira | ❌ | – |
| Baixar arquivo | ✅ | `test_features.test_drive_basics` |
| Baixar pasta como .zip | ❌ | – |
| Fazer uma cópia | ❌ | – |
| Com estrela (arquivo e pasta) | ✅ | `test_api.test_drive`, `test_features.test_drive_basics` |
| Recentes | ✅ | `test_api.test_drive`, `test_features.test_drive_basics` |
| Busca pelo nome | ✅ | `test_api.test_drive` |
| Busca dentro do conteúdo | ❌ | – |
| Prévia de imagem, vídeo, áudio, PDF e texto | ✅ HTML sem rodar scripts | `test_api.test_drive`, *navegador* |
| Prévia de Word, Excel e PowerPoint | ❌ Abre no app do Windows | – |
| Versões de um arquivo | ◐ A versão anterior vai para a Lixeira ao sincronizar celulares | `test_core.test_two_phones_keep_newest` |
| Lixeira e restaurar | ✅ | `test_api.test_drive`, `test_features.test_trash_split_between_apps` |
| Ordenar por nome, data e tamanho | ◐ Só por nome (pastas primeiro) | – |
| Ver em grade | ❌ Só lista | – |
| Painel de detalhes | ❌ | – |
| Espaço usado e livre | ✅ | *navegador* |
| Compartilhar | ❌ | – |
| Arquivos do celular (Documents, Download, WhatsApp) | ✅ Fica a versão mais nova | `test_core`, `test_incremental` |

### Os dois

| Função | Relicário | Verificação |
|---|---|---|
| Início com escolha entre Fotos e Drive | ✅ Cada um com menu, busca, lixeira e cor próprios | *navegador* |
| Aparelhos separados e combináveis | ✅ | `test_core.test_devices_are_separate_then_combined`, `test_api.test_combine_devices` |
| App no celular | ✅ PWA | `test_api.test_remote_access` |
| Acesso pela rede com HTTPS e senha | ✅ | `test_api.test_remote_access` |
| Português, English e Español | ✅ | *navegador* |
| Proteção contra desconexão no meio da cópia | ✅ | `test_incremental.test_disconnect_mid_copy_is_not_kept`, `test_core.test_card_removed_during_backup_and_send` |
