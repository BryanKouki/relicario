<p align="center"><img src="relicario/web/icon-192.png" width="96" alt=""></p>

# Relicário

**[English](#english)** · **[Português (Brasil)](#português-brasil)**

---

## English

Local backup of photos, videos and files to an external HDD or SSD, with the features of Google Photos and Google Drive. It is a Windows program with its own window, no cloud and no subscription. It can also be installed as an app on your phone, to browse what is on the drive over the network.

### Download and open

1. Download `Relicario-1.0.0-windows-x64.zip` from [Releases](../../releases).
2. Extract it anywhere: on the PC, or on the external drive itself, to carry it along.
3. Open `Relicario.exe`. The first time, choose the folder on the external drive.

Requires Windows 10 or 11, 64-bit. WebView2, the Windows window engine, already comes with both. The program is not signed, so Windows may show "Windows protected your PC": click **More info › Run anyway**.

#### Run from source

```powershell
python -m pip install -r requirements.txt
```

Then double-click `Relicario.pyw` (or run `python -m relicario`). Requires Python 3.12 or newer. To build the `.exe`: `python tools/build.py`, with `pyinstaller` installed.

#### Where files are kept

Folder names on the drive are always in English, whatever the interface language, so the same drive opens the same way in any language:

```
Relicario/
  Photos/2026/2026-11/...    photos and videos of the first device, by year and month, with their original names
  Drive/                     its files (Drive/Phone = Documents, Download, WhatsApp...; Drive/Slideshows = saved slideshows)
  A52s/Photos, A52s/Drive    each further device gets its own folder
  Trash/                     what was removed; only you delete it, in Explorer
  .relicario/                database (SQLite) and thumbnails
```

### Devices

Each device has its own photos and its own Drive. In **Devices › Combine…**, two devices show up together (for example "A52s + A32", someone's new and old phone):
- what each one already had is merged;
- repeated photos and older versions of a file go to the Trash;
- "Separate" undoes the combination for the next backups.

In the menu, "View" chooses which device (or combination) is open.

| Device | Backup | Send back |
|---|---|---|
| Android (USB, "File transfer") | photos, videos and common folders | yes |
| iPhone (USB, "Trust") | photos and videos | no (Apple only allows reading) |
| Camera or SD card | photos and videos | yes |

**Reading the phone:**
- the first read is complete;
- the next ones only look for what changed since the last read without errors: a final folder (no subfolders) whose date did not change is not even opened;
- a full read runs on its own every 30 days, and there is a **Full read** button in Devices for whenever you want;
- WhatsApp stickers are skipped.

Common folders that go to Drive: Documents, Download, Music, Recordings, WhatsApp documents and audio, and Telegram. When the same file comes from two combined phones, the newest version stays.

### Features

The program opens on a **home screen** that chooses between **Photos** and **Drive**: two separate apps, each with its own menu, search, trash and color (Photos in blue, Drive in green). Devices and Settings show up in both. The full list, compared with Google Photos and Google Drive, is in [FEATURES.md](FEATURES.md).

- **Photos:**
  - timeline by day and "On this day";
  - viewer with a details panel: date with time zone, camera and exposure, megapixels, source device and location with a map;
  - date, location (with a name, e.g. "Home") and description can be edited in Relicário only; the original file is never changed.
- **Collections:** Places (map with grouped thumbnails), Albums (create, sort, rename), Videos, Favorites, Screenshots and recordings, Recently added, Archive and Locked folder (with PIN).
- **Drive:** folders, drag-and-drop upload, preview of images, video, audio, PDF and text, move, rename, starred, recent, search and download.
- **People:**
  - groups photos by face, with names, "same person as" and hide, and names are searchable;
  - runs only on the computer (onnxruntime), after each backup;
  - the model (16 MB) is downloaded in Settings › AI on this computer and kept in the Relicário folder on the drive;
  - the text-search model (1.5 GB) can also be downloaded there; it will be used in a future version.
- **Suggestions (light AI):** similar photos (showing the sharpest), blurry photos and screenshots. The AI only suggests.
- **Slideshows:** photos and videos in full screen, with music, from a selection or an album. "Save as video" records 1920×1080 into Drive.
- **Send to device:**
  - "Put back where it was" returns each file to the same folder and name it had at backup time;
  - when the file already exists there, you choose "Copy and replace", "Copy and keep both" (becomes `(1)`) or "Don't copy".
- **Languages:** Português, English and Español, in Settings. The first time, it follows the system language.

### What it guarantees

- Nothing is deleted. Backup only copies, and the device is never touched. The Trash can be undone, and writing never overwrites.
- No duplicates within each device (BLAKE2 hash). The second backup skips, without reading again, what was already copied.
- Copies go through `.relicario/tmp` and only reach their final place once complete.
- If a cable comes loose mid-copy, the cut copy is discarded and copied again on the next backup.

### Phone app and network access

1. On the PC, open **Settings**, create a password and check "Allow network access".
2. On the phone, install the `relicario-ca.crt` certificate (linked on the Settings page).
3. Open `https://PC-IP:8443` in Chrome on the phone, sign in and tap ⋮ › **Install app**. On iPhone, use Safari › Share › **Add to Home Screen**.

The app opens in full screen with a bottom navigation bar, and the "Upload photos" button sends photos from the phone straight to the drive. To use it away from home, install Tailscale on the PC and the phone.

### Tests

```powershell
python -m unittest -v
```

---

## Português (Brasil)

Backup local de fotos, vídeos e arquivos em um HD ou SSD externo, com as funções do Google Fotos e do Google Drive. É um programa de Windows com janela própria, sem nuvem e sem mensalidade. Também pode ser instalado como app no celular, para ver o que está no HD pela rede.

### Baixar e abrir

1. Baixe `Relicario-1.0.0-windows-x64.zip` em [Releases](../../releases).
2. Extraia onde quiser: no PC, ou no próprio HD externo, para levar junto.
3. Abra `Relicario.exe`. Na primeira vez, escolha a pasta no HD externo.

Requer Windows 10 ou 11, de 64 bits. O WebView2, motor de janela do Windows, já vem nos dois. O programa não é assinado, então o Windows pode avisar "O Windows protegeu o computador": clique em **Mais informações › Executar assim mesmo**.

#### Rodar pelo código-fonte

```powershell
python -m pip install -r requirements.txt
```

Depois, dois cliques em `Relicario.pyw` (ou `python -m relicario`). Requer Python 3.12 ou mais novo. Para gerar o `.exe`: `python tools/build.py`, com o `pyinstaller` instalado.

#### Onde ficam os arquivos

Os nomes das pastas no HD são sempre em inglês, em qualquer idioma da tela, para o mesmo HD abrir igual em qualquer idioma (Photos = Fotos, Trash = Lixeira):

```
Relicario/
  Photos/2026/2026-11/... fotos e vídeos do primeiro aparelho, por ano e mês, com o nome original
  Drive/                  arquivos dele (Drive/Phone = Documents, Download, WhatsApp...; Drive/Slideshows = apresentações salvas)
  A52s/Photos, A52s/Drive cada aparelho seguinte tem a própria pasta
  Trash/                  o que saiu (a Lixeira); só você apaga, pelo Explorer
  .relicario/             banco (SQLite) e miniaturas
```

### Aparelhos

Cada aparelho tem as próprias fotos e o próprio Drive. Em **Aparelhos › Combinar…**, dois aparelhos passam a aparecer juntos (por exemplo, "A52s + A32", o celular novo e o antigo da mesma pessoa):
- o que cada um já tinha se junta;
- fotos repetidas e versões mais velhas de um arquivo vão para a Lixeira;
- "Separar" desfaz a combinação para os próximos backups.

No menu, "Ver" escolhe qual aparelho (ou combinação) está aberto.

| Aparelho | Backup | Enviar de volta |
|---|---|---|
| Android (USB, "Transferência de arquivos") | fotos, vídeos e pastas comuns | sim |
| iPhone (USB, "Confiar") | fotos e vídeos | não (a Apple só libera leitura) |
| Câmera ou cartão SD | fotos e vídeos | sim |

**Leitura do celular:**
- a primeira é completa;
- as seguintes procuram só o que mudou desde a última leitura sem erro: uma pasta final (sem subpastas) cuja data não mudou nem é aberta;
- uma leitura completa roda sozinha a cada 30 dias, e há o botão **Leitura completa** em Aparelhos, para quando quiser;
- figurinhas do WhatsApp são puladas.

Pastas comuns que vão para o Drive: Documents, Download, Music, Recordings, os documentos e áudios do WhatsApp, e o Telegram. Quando o mesmo arquivo vem de dois celulares combinados, fica a versão mais nova.

### Funções

O programa abre num **início** que escolhe entre **Fotos** e **Drive**: dois apps separados, cada um com menu, busca, lixeira e cor próprios (Fotos em azul, Drive em verde). Aparelhos e Preferências aparecem nos dois. A lista completa, comparada com o Google Fotos e o Google Drive, está em [FEATURES.md](FEATURES.md#português-brasil).

- **Fotos:**
  - linha do tempo por dia e "Neste dia";
  - visualizador com o painel de detalhes: data com fuso, câmera e exposição, MP, aparelho de origem e local com mapa;
  - data, local (com nome, ex.: "Casa") e descrição editáveis, só no Relicário; o arquivo original nunca é alterado.
- **Coleções:** Lugares (mapa com miniaturas agrupadas), Álbuns (criar, ordenar, renomear), Vídeos, Favoritos, Capturas de tela e gravações, Mais recentes, Arquivo e Pasta trancada (com PIN).
- **Drive:** pastas, envio por arrastar, prévia de imagem, vídeo, áudio, PDF e texto, mover, renomear, com estrela, recentes, busca e baixar.
- **Pessoas:**
  - agrupa as fotos por rosto, com nome, "é a mesma pessoa" e ocultar, e o nome entra na busca;
  - roda só no computador (onnxruntime), depois de cada backup;
  - o modelo (16 MB) é baixado em Preferências › IA no computador e fica na pasta do Relicário no HD;
  - ali também dá para baixar o modelo da busca por texto (1,5 GB), que será usado numa próxima versão.
- **Sugestões (IA leve):** fotos parecidas (mostrando a mais nítida), fotos tremidas e capturas de tela. A IA só sugere.
- **Apresentações:** fotos e vídeos em tela cheia, com música, a partir de uma seleção ou de um álbum. "Salvar como vídeo" grava em 1920×1080 no Drive.
- **Enviar para o aparelho:**
  - "Voltar para onde estava" devolve cada arquivo para a mesma pasta e com o mesmo nome que tinha no backup;
  - quando o arquivo já existe lá, você escolhe "Copiar e substituir", "Copiar e manter os dois" (vira `(1)`) ou "Não copiar".
- **Idiomas:** Português, English e Español, em Preferências. Na primeira vez, segue o idioma do sistema.

### O que ele garante

- Nada é apagado. O backup só copia, e o aparelho não é tocado. A Lixeira é reversível, e gravar nunca sobrescreve.
- Sem duplicatas dentro de cada aparelho (hash BLAKE2). O segundo backup pula, sem ler de novo, o que já foi copiado.
- A cópia passa por `.relicario/tmp` e só vai para o lugar final quando termina inteira.
- Se o cabo soltar no meio da cópia, a cópia cortada é descartada e copiada de novo no próximo backup.

### App no celular e acesso pela rede

1. No PC, abra **Preferências**, crie uma senha e marque "Liberar acesso pela rede".
2. No celular, instale o certificado `relicario-ca.crt` (link na própria página de Preferências).
3. Abra `https://IP-do-PC:8443` no Chrome do celular, entre e toque em ⋮ › **Instalar app**. No iPhone, use o Safari › Compartilhar › **Adicionar à Tela de Início**.

O app abre em tela cheia, com a barra de navegação embaixo, e o botão "Enviar fotos" manda fotos do celular direto para o HD. Para usar fora de casa, instale o Tailscale no PC e no celular.

### Testes

```powershell
python -m unittest -v
```
