# Ponte para celulares e cameras via USB (MTP/PTP), usando o mesmo motor de copia do Explorer.
# Nunca apaga nada no aparelho. Saida: uma linha JSON por resultado. Mantenha este arquivo em ASCII.
param([string]$Cmd, [string]$Dev, [string]$A, [string]$B)
$ErrorActionPreference = 'Stop'
$utf8 = New-Object Text.UTF8Encoding $false
[Console]::OutputEncoding = $utf8
$shell = New-Object -ComObject Shell.Application
$media = '.jpg .jpeg .png .heic .heif .webp .gif .bmp .tif .tiff .avif .dng .cr2 .cr3 .nef .arw .raf .orf .rw2 .mp4 .mov .m4v .3gp .avi .mkv .mts .m2ts .webm'.Split(' ')
$flags = 4 + 16 + 512 + 1024  # sem dialogo de progresso, "sim para todos", sem confirmar pasta, sem UI de erro

$mediaSet = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::OrdinalIgnoreCase)
foreach ($e in $media) { [void]$mediaSet.Add($e) }
$out = [Console]::Out
# Linha JSON montada a mao: com dezenas de milhares de arquivos, ConvertTo-Json e funcoes pequenas pesam mais que o celular.
function Js([string]$t) { '"' + $t.Replace('\', '\\').Replace('"', '\"') + '"' }
function Stamp($it) { $v = $it.ExtendedProperty('System.DateModified'); if ($v) { ([DateTimeOffset][DateTime]::SpecifyKind($v, 'Utc')).ToUnixTimeSeconds() } else { 0 } }
function Emit($o) { [Console]::Out.WriteLine((ConvertTo-Json $o -Compress)); [Console]::Out.Flush() }
function NameOf($it) { $n = $it.ExtendedProperty('System.FileName'); if ($n) { $n } else { $it.Name } }
# No MTP, .Size e .ModifyDate vem vazios; as propriedades do Windows trazem os valores certos.
function SizeOf($it) { $v = $it.ExtendedProperty('System.Size'); if ($v -ne $null) { [long]$v } else { [long]$it.Size } }
function DateOf($it) { $v = $it.ExtendedProperty('System.DateModified'); if ($v) { Unix ([DateTime]::SpecifyKind($v, 'Utc')) } else { Unix $it.ModifyDate } }
function Unix($d) { try { [long]([DateTimeOffset]$d).ToUnixTimeSeconds() } catch { [long]0 } }
function Devices { @($shell.NameSpace(17).Items()) | Where-Object { $_.IsFolder -and -not $_.IsFileSystem } }

# Identidade fixa do aparelho: o numero de serie do USB (igual em qualquer PC e porta).
# O caminho do Shell traz o ID que o Windows inventa por porta; o "pai" USB traz o serial (ex.: USB\VID_1234&PID_5678\ABC123XYZ).
function StableKey($d) {
  if ($d.Path -match '\\\?\\([^#]+)#([^#]+)#([^#]+)#\{') {
    $inst = "$($Matches[1])\$($Matches[2])\$($Matches[3])"
    foreach ($id in @($inst, (Get-PnpDeviceProperty -InstanceId $inst -KeyName 'DEVPKEY_Device_Parent' -ErrorAction SilentlyContinue).Data)) {
      if ($id -match '^USB\\VID_([0-9A-F]{4})&PID_([0-9A-F]{4})\\([^&\\]+)$') { return "usb:$($Matches[1]):$($Matches[2]):$($Matches[3])".ToLower() }
    }
  }
  "nome:$($d.Name)"  # sem serial: o nome do aparelho (mudar o nome no celular cria um aparelho novo)
}

$folders = @{}
function Folder([string]$rel) {
  if ($folders.ContainsKey($rel)) { return $folders[$rel] }
  if (-not $rel) { return $root }
  $i = $rel.LastIndexOf('/')
  $pf = if ($i -lt 0) { $root } else { Folder $rel.Substring(0, $i) }
  if (-not $pf) { return $null }
  $leaf = $rel.Substring($i + 1)
  $it = @($pf.Items()) | Where-Object { $_.IsFolder -and $_.Name -eq $leaf } | Select-Object -First 1
  if (-not $it) { return $null }
  $folders[$rel] = $it.GetFolder
  $folders[$rel]
}

function EnsureFolder([string]$rel) {
  $f = Folder $rel
  if ($f) { return $f }
  $i = $rel.LastIndexOf('/')
  if ($i -lt 0) { throw "Escolha uma pasta dentro do armazenamento do aparelho" }
  $parent = EnsureFolder $rel.Substring(0, $i)
  $parent.NewFolder($rel.Substring($i + 1))
  Start-Sleep -Milliseconds 300
  $f = Folder $rel
  if (-not $f) { throw "Nao foi possivel criar a pasta $rel no aparelho" }
  $f
}

$files = @{}
function FileItem([string]$rel) {
  $i = $rel.LastIndexOf('/')
  if ($i -lt 0) { return $null }
  $dir = $rel.Substring(0, $i)
  if (-not $files.ContainsKey($dir)) {
    $map = @{}
    $f = Folder $dir
    if ($f) { foreach ($it in $f.Items()) { if (-not $it.IsFolder) { $map[(NameOf $it)] = $it } } }
    $files[$dir] = $map
  }
  $files[$dir][$rel.Substring($i + 1)]
}

# Pastas comuns (Documents, Download...) tambem entram, para o Drive do grupo; $A = lista separada por |
$incl = @(if ($A) { $A.Split('|') })
function Wanted([string]$p) {  # p = caminho sem o nome do armazenamento
  foreach ($i in $incl) { if ($p.StartsWith("$i/", [StringComparison]::OrdinalIgnoreCase)) { return $true } }
  $false
}

# Leitura por novidades: $B = arquivo com a data de corte (1a linha) e as pastas finais da leitura anterior.
# Uma pasta final (sem subpastas) com data anterior ao corte nao ganhou nem perdeu arquivos: nem e listada.
$cut = [long]0
$leaves = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::OrdinalIgnoreCase)
if ($Cmd -eq 'scan' -and $B) {
  $lines = [IO.File]::ReadAllLines($B, $utf8)
  if ($lines.Count) { $cut = [long]$lines[0] }
  foreach ($l in ($lines | Select-Object -Skip 1)) { [void]$leaves.Add($l) }
}

function Walk($f, [string]$rel) {
  $subs = 0
  foreach ($it in $f.Items()) {
    if ($it.IsFolder) {
      $n = $it.Name
      # pula pastas ocultas (.thumbnails, .Statuses), dados de apps, figurinhas do WhatsApp e zips (que o Shell trata como pasta)
      if ($n.StartsWith('.') -or "$rel$n" -match '(^|/)Android/(data|obb)$' -or $n -match '\.zip$' -or $n -match 'Stickers$') { continue }
      $subs++
      $r = "$rel$n"
      if ($cut -gt 0 -and $leaves.Contains($r) -and (DateOf $it) -lt $cut) { Emit @{ d = $r; leaf = 1 }; continue }
      Walk ($it.GetFolder) "$r/"
    } else {
      $n = $it.ExtendedProperty('System.FileName'); if (-not $n) { $n = $it.Name }
      $p = "$rel$n"
      $dot = $n.LastIndexOf('.')
      $isMedia = $dot -ge 0 -and $mediaSet.Contains($n.Substring($dot))
      if ($isMedia -or (Wanted ($p.Substring($p.IndexOf('/') + 1)))) {
        $sz = $it.ExtendedProperty('System.Size'); if ($sz -eq $null) { $sz = $it.Size }
        $out.WriteLine('{"p":' + (Js $p) + ',"s":' + [long]$sz + ',"m":' + (Stamp $it) + ',"k":"' + $(if ($isMedia) { 'm' } else { 'f' }) + '"}')
      }
    }
  }
  if ($rel) { Emit @{ d = $rel.TrimEnd('/'); leaf = [int]($subs -eq 0) } }
}

# Espera a copia do Shell terminar: um arquivo na pasta, tamanho estavel e liberado para leitura.
function WaitFile([string]$dir, [long]$expect) {
  $sw = [Diagnostics.Stopwatch]::StartNew(); $last = -1
  $limit = 60000 + $expect / 1000  # 60 s + 1 MB/s de margem
  while ($sw.ElapsedMilliseconds -lt $limit) {
    $f = Get-ChildItem -LiteralPath $dir -File -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($f) {
      if ($f.Length -eq $last -and ($f.Length -gt 0 -or $expect -eq 0)) {
        try { $s = [IO.File]::Open($f.FullName, 'Open', 'Read', 'None'); $s.Close(); return $f.FullName } catch {}
      }
      $last = $f.Length
    }
    Start-Sleep -Milliseconds 40
  }
  $null
}

function SizeOnDevice($f, [string]$name) {
  foreach ($it in $f.Items()) { if (-not $it.IsFolder -and (NameOf $it) -eq $name) { return (SizeOf $it) } }
  -1
}

try {
  if ($Cmd -eq 'devices') {
    foreach ($d in Devices) { Emit @{ name = $d.Name; key = (StableKey $d) } }
    exit 0
  }
  $root = (Devices | Where-Object { $_.Name -eq $Dev } | Select-Object -First 1)
  if (-not $root) { throw "DESCONECTADO" }
  $root = $root.GetFolder
  if (@($root.Items()).Count -eq 0) { throw "BLOQUEADO" }  # Android bloqueado ou USB em "so carregar"

  switch ($Cmd) {
    'scan' { Walk $root '' }
    'list' {
      $f = Folder $A
      if (-not $f) { throw "Pasta nao encontrada: $A" }
      foreach ($it in $f.Items()) {
        if ($it.IsFolder) { $out.WriteLine('{"name":' + (Js $it.Name) + ',"dir":true}'); continue }
        $n = $it.ExtendedProperty('System.FileName'); if (-not $n) { $n = $it.Name }
        $sz = $it.ExtendedProperty('System.Size'); if ($sz -eq $null) { $sz = $it.Size }
        $out.WriteLine('{"name":' + (Js $n) + ',"dir":false,"size":' + [long]$sz + ',"mtime":' + (Stamp $it) + '}')
      }
    }
    'pull' {  # A = lista de caminhos (UTF-8), B = pasta temporaria no cofre
      $i = 0
      foreach ($rel in [IO.File]::ReadAllLines($A, $utf8)) {
        $dst = Join-Path $B ([string]$i)
        [void](New-Item -ItemType Directory -Force -Path $dst)
        try {
          $it = FileItem $rel
          if (-not $it) { throw 'arquivo nao encontrado no aparelho' }
          $shell.NameSpace($dst).CopyHere($it, $flags)
          $got = WaitFile $dst (SizeOf $it)
          if (-not $got) { throw 'a copia nao terminou (aparelho bloqueado ou desconectado?)' }
          Emit @{ i = $i; f = $got }
        } catch { Emit @{ i = $i; e = "$_" } }
        $i++
      }
    }
    'send' {  # A = lista "origem<TAB>nome<TAB>substituir", B = pasta destino no aparelho
      $f = EnsureFolder $B
      foreach ($line in [IO.File]::ReadAllLines($A, $utf8)) {
        $src, $name, $replace = $line.Split("`t")
        try {
          $size = (Get-Item -LiteralPath $src).Length
          $f.CopyHere($src, $flags)
          # shortcut: ao substituir um arquivo de mesmo tamanho nao ha como ver o fim pelo Shell; espera um tempo proporcional
          if ($replace -eq '1') { Start-Sleep -Milliseconds ([Math]::Min(600000, 500 + $size / 20000)) }
          $sw = [Diagnostics.Stopwatch]::StartNew(); $ok = $false
          while ($sw.ElapsedMilliseconds -lt (60000 + $size / 1000)) {
            if ((SizeOnDevice $f $name) -eq $size) { $ok = $true; break }
            Start-Sleep -Milliseconds 250
          }
          if (-not $ok) { throw 'o arquivo nao apareceu no aparelho (ele aceita gravacao pela USB?)' }
          Emit @{ name = $name }
        } catch { Emit @{ name = $name; e = "$_" } }
      }
    }
  }
} catch {
  Emit @{ fatal = "$_" }
  exit 1
}
