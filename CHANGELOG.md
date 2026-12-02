# Changelog

**[English](#english)** · **[Português (Brasil)](#português-brasil)**

---

## English

All notable changes to Relicário are recorded here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and versions follow [Semantic Versioning](https://semver.org/).

### [1.0.0] - 2026-12-02

First release.

#### Added

**Home screen with two apps**
- The program opens on a screen that chooses between **Photos** and **Drive**.
- Each has its own menu, search, trash and color (Photos in blue, Drive in green).
- Devices and Settings show up in both. On the phone, the bottom bar changes with the app.

**Backup**
- Backup of Android phones and iPhones over USB cable, of cameras and of memory cards, without installing anything on the device.
- Import from any computer folder.
- From the phone come photos and videos from every folder, plus Documents, Download, Music, Recordings, WhatsApp documents and audio, and Telegram, which go to Drive.
- No duplicates: each file is identified by its content (BLAKE2), so the same file never gets in twice, even under another name.
- Incremental reads: after the first read, backup only opens the folders that changed, making reads several times faster.
- Automatic full read every 30 days and through the "Full read" button.
- WhatsApp stickers, hidden thumbnails and app data are skipped.
- The phone is recognized by its USB serial number: it is the same device on any PC and any port.

**Devices**
- Each device has its own photos and its own Drive.
- "Combine" joins two devices (for example, a new and an old phone) and they show up together as "A52s + A32". When the same file comes from both, the newest version stays.
- "Separate" undoes the combination for the next backups.

**Photos**
- Timeline by day, in a justified layout that opens fast even with 100,000 photos.
- "On this day": photos from the same day in previous years.
- Viewer with zoom (mouse wheel, double click, pinch), drag, keyboard shortcuts and the photo always whole on screen.
- Details panel: date with time zone, camera, aperture, exposure, focal length, ISO, megapixels, source device, size and location.
- Map in the details panel: one click opens Relicário at that spot, and there is a link to Google Maps.
- Editable date, location (with a name, like "Home") and description. The change stays in Relicário only; the original file is never changed.
- Collections: Places (map with grouped thumbnails), People, Albums, Videos, Favorites, Screenshots and recordings, Recently added, Archive and Locked folder (with PIN).
- Search by name, camera, date, spelled-out month, place, description and person's name.
- Support for iPhone HEIC, RAW, PNG, WEBP, MP4 and MOV.

**Slideshows**
- Photos and videos in full screen, from a selection or an album, with gentle zoom, transitions and a blurred background for portrait photos.
- Videos with sound, and the music lowers while a video speaks. Music from Drive or from the computer.
- **Save as video**: records the slideshow at 1920×1080 (WebM) and keeps it in Drive, in the Slideshows folder.

**People (AI on the computer)**
- Face recognition that runs only on the computer (onnxruntime), sending nothing to the internet.
- Add a name, "same person as…" and hide.
- The model (16 MB) is downloaded in Settings, checked by SHA-256 and kept in the Relicário folder on the drive.
- The text-search model (1.5 GB) can also be downloaded in Settings; search comes in a future version.

**Suggestions (light AI)**
- Similar photos, taken in a row, showing the sharpest.
- Shaky or blurry photos.
- Screenshots (JPG and PNG).
- It only suggests; it never moves or deletes anything on its own.

**Drive**
- Folders, drag-and-drop upload, preview of images, video, audio, PDF and text.
- Move, rename, star, recent, search and download.
- Its own Trash, separate from the Photos trash, with previous versions of files.

**Send to device**
- "Put back where it was": each file returns to the same folder and name it had at backup time, identical byte for byte. If it was in two folders, it returns to both.
- When the file already exists on the device, you choose "Copy and replace", "Copy and keep both" (becomes `(1)`) or "Don't copy", with the option to apply the choice to the next conflicts.

**Languages**
- Português, English and Español, chosen in Settings. The first time, it follows the system language.
- Dates and numbers follow the language. A new language is one dictionary file.

**Phone and network access**
- Installable phone app (PWA), with a bottom navigation bar and photo upload from the phone to the drive.
- Access from other devices over HTTPS with its own certificate and a password.
- Away from home, it works with Tailscale.

**Documentation**
- FEATURES.md: feature-by-feature comparison with Google Photos and Google Drive, with how each one is checked.

#### Security and data
- Nothing is deleted:
  - backup only copies;
  - the Trash can be undone;
  - writing never overwrites: a repeated name becomes `name (1)`.
- Folder names on the drive (Photos, Drive, Trash) are the same in any interface language.
- Copies go through a temporary folder and only reach their final place once complete.
- Protection against disconnection mid-copy (loose cable, locked phone, removed card, drive turned off):
  - the copy is checked against the size reported by the device and, when the iPhone converts, the image must open whole;
  - a cut copy is discarded, counts as an error and is copied again on the next backup;
  - incremental reads do not move forward while there are errors;
  - when sending to a card, the file only gets its final name once complete.
- Sending to a phone stops if the destination folder cannot be read, instead of risking an overwrite.
- The local window requires a per-session token and only accepts 127.0.0.1 and localhost; network access requires a password.
- HTML files in Drive open without permission to run scripts.
- A phone does one operation at a time, because simultaneous reads can return incomplete lists.

---

## Português (Brasil)

Todas as mudanças importantes do Relicário ficam registradas aqui.
O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e as versões seguem o [Versionamento Semântico](https://semver.org/lang/pt-BR/).

### [1.0.0] - 2026-12-02

Primeira versão.

#### Adicionado

**Início com dois apps**
- O programa abre numa tela que escolhe entre **Fotos** e **Drive**.
- Cada um tem menu, busca, lixeira e cor próprios (Fotos em azul, Drive em verde).
- Aparelhos e Preferências aparecem nos dois. No celular, a barra de baixo muda conforme o app.

**Backup**
- Backup de celulares Android e iPhone pelo cabo USB, de câmeras e de cartões de memória, sem instalar nada no aparelho.
- Importação de qualquer pasta do computador.
- Do celular vêm fotos e vídeos de todas as pastas, e também Documents, Download, Music, Recordings, os documentos e áudios do WhatsApp e o Telegram, que vão para o Drive.
- Sem duplicatas: cada arquivo é identificado pelo conteúdo (BLAKE2), então o mesmo arquivo não entra duas vezes, mesmo com outro nome.
- Leitura por novidades: depois da primeira leitura, o backup só abre as pastas que mudaram, e a leitura fica várias vezes mais rápida.
- Leitura completa automática a cada 30 dias e pelo botão "Leitura completa".
- Figurinhas do WhatsApp, miniaturas ocultas e dados de apps são pulados.
- O celular é reconhecido pelo número de série USB: é o mesmo aparelho em qualquer PC e em qualquer porta.

**Aparelhos**
- Cada aparelho tem as próprias fotos e o próprio Drive.
- "Combinar" junta dois aparelhos (por exemplo, o celular novo e o antigo) e eles aparecem juntos como "A52s + A32". Quando o mesmo arquivo vem dos dois, fica a versão mais nova.
- "Separar" desfaz a combinação para os próximos backups.

**Fotos**
- Linha do tempo por dia, em layout justificado, que abre rápido mesmo com 100 mil fotos.
- "Neste dia": fotos do mesmo dia em anos anteriores.
- Visualizador com zoom (roda do mouse, duplo clique, pinça), arrastar, teclas de atalho e foto sempre inteira na tela.
- Painel de detalhes: data com fuso, câmera, abertura, exposição, distância focal, ISO, megapixels, aparelho de origem, tamanho e local.
- Mapa embutido no painel de detalhes: um clique abre o Relicário naquele ponto, e há um link para o Google Maps.
- Data, local (com nome, como "Casa") e descrição editáveis. A mudança fica só no Relicário; o arquivo original nunca é alterado.
- Coleções: Lugares (mapa com miniaturas agrupadas), Pessoas, Álbuns, Vídeos, Favoritos, Capturas de tela e gravações, Mais recentes, Arquivo e Pasta trancada (com PIN).
- Busca por nome, câmera, data, mês por extenso, lugar, descrição e nome de pessoa.
- Suporte a HEIC do iPhone, RAW, PNG, WEBP, MP4 e MOV.

**Apresentações**
- Fotos e vídeos em tela cheia, a partir de uma seleção ou de um álbum, com zoom suave, transições e fundo desfocado para fotos em pé.
- Vídeos com som, e a música abaixa enquanto o vídeo fala. Música do Drive ou do computador.
- **Salvar como vídeo**: grava a apresentação em 1920×1080 (WebM) e guarda no Drive, na pasta Slideshows.

**Pessoas (IA no computador)**
- Reconhecimento de rostos que roda só no computador (onnxruntime), sem enviar nada para a internet.
- Dar nome, "é a mesma pessoa que…" e ocultar.
- O modelo (16 MB) é baixado em Preferências, conferido por SHA-256 e guardado na pasta do Relicário no HD.
- O modelo da busca por texto (1,5 GB) também pode ser baixado em Preferências; a busca chega numa versão futura.

**Sugestões (IA leve)**
- Fotos parecidas, tiradas em sequência, mostrando a mais nítida.
- Fotos tremidas ou desfocadas.
- Capturas de tela (JPG e PNG).
- Só sugere; nunca move nem apaga nada sozinha.

**Drive**
- Pastas, envio arrastando arquivos, prévia de imagem, vídeo, áudio, PDF e texto.
- Mover, renomear, marcar com estrela, recentes, busca e baixar.
- Lixeira própria, separada da do Fotos, com as versões anteriores dos arquivos.

**Enviar para o aparelho**
- "Voltar para onde estava": cada arquivo volta para a mesma pasta e com o mesmo nome que tinha no backup, idêntico byte a byte. Se estava em duas pastas, volta para as duas.
- Quando o arquivo já existe no aparelho, você escolhe "Copiar e substituir", "Copiar e manter os dois" (vira `(1)`) ou "Não copiar", com a opção de aplicar a escolha aos próximos conflitos.

**Idiomas**
- Português, English e Español, escolhidos em Preferências. Na primeira vez, segue o idioma do sistema.
- Datas e números seguem o idioma. Um idioma novo é um arquivo de dicionário.

**Celular e acesso pela rede**
- App instalável no celular (PWA), com barra de navegação embaixo e envio de fotos do celular para o HD.
- Acesso por outros aparelhos em HTTPS com certificado próprio e senha.
- Fora de casa, funciona com o Tailscale.

**Documentação**
- FEATURES.md: comparação, função por função, com o Google Fotos e o Google Drive, com a verificação de cada uma.

#### Segurança e dados
- Nada é apagado:
  - o backup só copia;
  - a Lixeira é reversível;
  - gravar nunca sobrescreve: um nome repetido vira `nome (1)`.
- Os nomes das pastas no HD (Photos, Drive, Trash) são os mesmos em qualquer idioma da tela.
- Cópias passam por uma pasta temporária e só vão para o lugar final quando terminam inteiras.
- Proteção contra desconexão no meio da cópia (cabo solto, celular bloqueado, cartão removido, HD desligado):
  - a cópia é conferida contra o tamanho informado pelo aparelho e, quando o iPhone converte, a imagem precisa abrir inteira;
  - uma cópia cortada é descartada, conta como erro e é copiada de novo no próximo backup;
  - a leitura por novidades não avança enquanto houver erro;
  - ao enviar para cartão, o arquivo só ganha o nome final depois de completo.
- O envio para o celular para se a pasta de destino não puder ser lida, em vez de arriscar sobrescrever.
- A janela local exige um token por sessão e só aceita os endereços 127.0.0.1 e localhost; o acesso pela rede exige senha.
- Arquivos HTML do Drive são abertos sem permissão para rodar scripts.
- Um celular faz uma operação por vez, porque leituras simultâneas podem devolver listas incompletas.

[1.0.0]: https://github.com/YOUR-USER/relicario/releases/tag/v1.0.0
