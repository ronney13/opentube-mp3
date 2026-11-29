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

> O repositório desta pasta **já está inicializado e com o commit feito**. Se você
> estiver usando esta cópia, pule esta etapa e vá direto para a Etapa 3.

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
O comando acima já envia os commits existentes; não execute o push da Opção B.

### Opção B — repositório que já existe

```bat
git remote add origin https://github.com/SEU-USUARIO/SEU-REPO.git
git push -u origin main
```

Se o repositório remoto já tiver um README, use antes do push:

```bat
git pull origin main --allow-unrelated-histories
```

## 3.1 Secrets de assinatura (opcional, recomendado)

Para que o GitHub Actions assine os EXE/MSI com seu certificado Code Signing,
adicione os secrets `SIGNING_CERT_PFX` (o `.pfx` em base64) e
`SIGNING_CERT_PASSWORD` em *Settings → Secrets and variables → Actions*.
O passo a passo está em `Windows/SIGNING.md`. Sem os secrets, os artefatos são
publicados sem assinatura e o SmartScreen pode avisar.

## 4. Publicar os instaladores (escolha UMA opção)

> **Importante:** não faça as duas coisas para a mesma versão. O workflow
> `.github/workflows/build.yml` publica o release automaticamente ao receber uma tag
> `v*`. Se você também criar o release manualmente com `gh release create`, o release
> será criado/substituído duas vezes e os assets podem divergir.

### Opção 1 (recomendada) — tag dispara o workflow

O workflow compila MSI, EXE moderno, EXE Inno Setup e pacotes Linux, anexa todos os
artefatos ao release e gera as notas automaticamente. Basta:

```bat
git tag v1.1.1
git push origin v1.1.1
```

Acompanhe com `gh run list --workflow=build.yml` e abra com
`gh release view v1.1.1 --web`. **Não** execute `gh release create` nesta opção.
Execuções manuais (`workflow_dispatch`) apenas geram artefatos; não publicam release.

### Opção 2 — release manual (sem CI)

Use apenas se o workflow não estiver disponível. Gere os instaladores localmente e
crie o release; o `gh release create` cria a tag no remoto, então **não** faça
`git push origin v1.1.1` depois (isso dispararia o workflow e duplicaria o release):

```bat
gh release create v1.1.1 ^
  Installer\output\OpenTubeMP3-Setup.msi ^
  Installer\output\OpenTubeMP3-Setup-Moderno.exe ^
  Installer\output\OpenTubeMP3-Setup-v1.1.1.exe ^
  Installer\output\opentube-mp3_1.1.1_all.deb ^
  --title "OpenTube MP3 v1.1.1" --generate-notes
```

Para **complementar** um release já existente (por exemplo, após compilar em Linux):

```bat
gh release upload v1.1.1 "Installer\output\*.rpm" "Installer\output\*.AppImage" "Installer\output\*.flatpak"
```

## 5. Verificação

```bat
git remote -v
git log --oneline -3
gh repo view --web
gh release view v1.1.1 --web
```
