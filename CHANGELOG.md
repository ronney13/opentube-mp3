# Changelog — OpenTube MP3

## 1.1.2 (2026-11-29)

- Layout reorganizado em cards: entrada/busca à esquerda, configurações/ações à
  direita e fila/registro em painel inferior redimensionável.
- Instaladores e pacotes atualizados para a versão 1.1.2, com novo `ProductCode`.

## 1.1.1 (2026-11-29)

- Interface renovada com acento índigo, cabeçalho com barra de destaque,
  tipografia consistente, botões com hover e linhas zebradas nas tabelas.
- Todos os instaladores e pacotes atualizados para a versão 1.1.1.
- Novo `ProductCode` no MSI para permitir atualização limpa via `MajorUpgrade`.

## 1.1.0 (2026-11-28)

### Instaladores
- Windows: EXE moderno (WPF, tema claro/escuro), MSI (WiX 5) e EXE Inno Setup.
- Linux: `.deb`, `.rpm` (noarch), AppImage e Flatpak.
- GitHub Actions compila todos os formatos e publica Release ao receber uma tag `v*`.
- Infraestrutura de assinatura digital com certificado OV/EV (`Windows/sign.ps1`).
- Assinatura autoassinada opcional apenas para teste local (`Windows/sign_local_test.ps1`).

### Correções
- `yt-dlp` passou de dependência opcional para obrigatória nos pacotes Linux.
- MSI passou a instalar em `Program Files` (64 bits), não em `Program Files (x86)`.
- Corrigida a assinatura do P/Invoke `MsiEnumRelatedProducts` no instalador moderno.
- Detecção/desinstalação via `UpgradeCode`, compatível com `MajorUpgrade`.
- Bomba de eventos do Tkinter não morria mais após um evento com erro.
- `self.config` não sobrescreve mais o método `config()` do `tk.Tk`.
- Configurações no Linux passaram para `~/.config/OpenTubeMP3/`.
- CLI retorna código de erro quando um download falha e valida a qualidade `-q`.
- Versão exibida na interface corrigida para `1.1.0`.
- Flatpak: removidas opções `--with-tcltk-*` (incompatíveis com Python 3.11+).
- AppImage: fallback para PEP 668, `ARCH=x86_64` e `yt-dlp` embutido.
- `.deb`: modo `ar` corrigido e verificação reforçada de md5sums/permissões.

### Melhorias
- Interface renovada: acento índigo, cabeçalho com barra de destaque, tipografia
  consistente, botões com hover, progressbar combinado com o tema, linhas
  zebradas nas tabelas e ícones/textos com acentuação correta.
- Scripts de compilação com checagem de erro e pausa condicional.
- Download do FFmpeg com retry, validação e limpeza segura.
- README, `Linux/README.md`, `PUBLISH.md` e `Windows/SIGNING.md` atualizados.
