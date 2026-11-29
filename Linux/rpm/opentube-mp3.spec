Name:           opentube-mp3
Version:        1.1.2
Release:        1%{?dist}
Summary:        Downloader e conversor de audio com temas claro e escuro
License:        MIT
URL:            https://github.com/
Source0:        opentube-mp3-%{version}.tar.gz
BuildArch:      noarch

# yt-dlp e importado na inicializacao (app.py/downloader.py): dependencia firme.
Requires:       python3
Requires:       python3-tkinter
Requires:       ffmpeg
Requires:       yt-dlp

%description
OpenTube MP3 baixa o audio de sites compativeis com yt-dlp e converte para
MP3, M4A, WAV ou OGG. Inclui playlists, fila de downloads, tags ID3, capa,
busca integrada e interface em portugues com temas claro e escuro.

%prep
%setup -q

%build
# Aplicacao em Python puro: nada a compilar.

%install
install -d %{buildroot}%{_datadir}/%{name}
for arquivo in main.py app.py downloader.py cli.py icon.ico icon.png requirements.txt; do
    install -m 644 "$arquivo" %{buildroot}%{_datadir}/%{name}/
done
install -Dm 755 opentube-mp3 %{buildroot}%{_bindir}/opentube-mp3
install -Dm 644 opentube-mp3.desktop %{buildroot}%{_datadir}/applications/opentube-mp3.desktop
install -Dm 644 icon.png %{buildroot}%{_datadir}/pixmaps/opentube-mp3.png
install -Dm 644 icon-128.png %{buildroot}%{_datadir}/icons/hicolor/128x128/apps/opentube-mp3.png
# Caminho literal: a macro "licensedir" nao existe em rpmbuild antigo (RHEL 7/8).
install -Dm 644 LICENSE %{buildroot}%{_datadir}/licenses/%{name}/LICENSE
install -Dm 644 README.md %{buildroot}%{_docdir}/%{name}/README.md

%files
%{_bindir}/opentube-mp3
%{_datadir}/%{name}/
%{_datadir}/applications/opentube-mp3.desktop
%{_datadir}/pixmaps/opentube-mp3.png
%{_datadir}/icons/hicolor/128x128/apps/opentube-mp3.png
%license %{_datadir}/licenses/%{name}/LICENSE
%doc %{_docdir}/%{name}/README.md

%changelog
* Sun Nov 29 2026 OpenTube MP3 contributors <opentube-mp3@example.com> - 1.1.2-1
- Versao 1.1.2: interface renovada, conversao MP3/M4A/WAV/OGG, playlists,
  tags ID3 e temas claro/escuro.
