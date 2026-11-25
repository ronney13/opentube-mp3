# Publicar o OpenTube MP3 no GitHub

O repositório local já está organizado. Os binários grandes (`ffmpeg.exe`, `.exe`,
`.msi`, `.deb`, `.rpm`, `.AppImage`, `.flatpak`) ficam fora do Git (`.gitignore`):
 eles devem ser anexados a um **Release**, não commitados.

## 1. Ferramentas

```bat
winget install --id Git.Git -e --source winget --accept-package-agreements
winget install --id GitHub.cli -e --source winget --accept-package-agreements
```

Feche e reabra o terminal depois da instalação.

## 2. Inicializar o repositório local

```bat
cd /d "C:\Users\ronne\Documents\Projeto Padrão\OpenTubeMP3"
git init -b main
git add .
git status
git commit -m "OpenTube MP3: instaladores Windows e Linux"
```

## 3. Enviar para o GitHub

### Opção A — criar um repositório novo

```bat
gh auth login
gh repo create opentube-mp3 --public --source=. --remote=origin --push
```

Troque `opentube-mp3` pelo nome desejado. Use `--private` se quiser repositório privado.

### Opção B — repositório que já existe

```bat
git remote add origin https://github.com/SEU-USUARIO/SEU-REPO.git
git push -u origin main
```

Se o repositório remoto já tiver um README, use antes do push:

```bat
git pull origin main --allow-unrelated-histories
```

## 4. Anexar os instaladores a um Release

Gere os instaladores (veja o README) e depois:

```bat
gh release create v1.1.0 ^
  Installer\output\OpenTubeMP3-Setup.msi ^
  Installer\output\OpenTubeMP3-Setup-Moderno.exe ^
  Installer\output\OpenTubeMP3-Setup-v1.1.0.exe ^
  Installer\output\opentube-mp3_1.1.0_all.deb ^
  --title "OpenTube MP3 v1.1.0" --generate-notes
```

Os pacotes `.rpm`, `.AppImage` e `.flatpak` são gerados em máquina Linux e podem
ser anexados depois com `gh release upload v1.1.0 Installer\output\*.rpm
Installer\output\*.AppImage Installer\output\*.flatpak` ou pelo botão
*Edit release* no site. Alternativamente, crie uma tag `v1.1.0`: o workflow
`.github/workflows/build.yml` compila tudo e publica o release automaticamente.

## 5. Verificação

```bat
git remote -v
git log --oneline -3
gh repo view --web
```
