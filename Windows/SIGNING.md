# Assinatura digital dos instaladores Windows

Assinar os `.exe`/`.msi` com um certificado **Code Signing** de uma autoridade
reconhecida identifica o publicador e reduz os avisos do Windows/SmartScreen.
Não é possível eliminar o SmartScreen com certificado autoassinado: ele só é confiável
na máquina onde foi instalado manualmente na raiz de confiança.

## O que é assinado

- `Installer\output\*.exe` (EXE moderno e EXE do Inno Setup)
- `Installer\output\*.msi`

O `ffmpeg.exe` de terceiros não é assinado por nós — ele é distribuído dentro do
pacote, cuja assinatura cobre o conjunto.

## Certificado: OV ou EV

| Tipo | Efeito no SmartScreen | Observação |
|---|---|---|
| **EV Code Signing** | Normalmente sem aviso desde o primeiro download | Exige token/HSM; a chave não sai do hardware |
| **OV Code Signing** | O aviso pode aparecer até o arquivo ganhar reputação | Funciona com `.pfx` exportável, mais barato |

Com OV, a reputação é construída com downloads e instalações legítimos; assinar
não elimina o aviso imediatamente. Com EV, o filtro costuma confiar de imediato.

## GitHub Actions (recomendado)

Crie dois secrets no repositório (*Settings → Secrets and variables → Actions → New repository secret*):

| Secret | Conteúdo |
|---|---|
| `SIGNING_CERT_PFX` | Conteúdo do `.pfx` em **base64** (texto único) |
| `SIGNING_CERT_PASSWORD` | Senha do `.pfx` |

Para gerar o base64 do certificado (em uma máquina segura):

```powershell
[Convert]::ToBase64String([IO.File]::ReadAllBytes("C:\caminho\cert.pfx"))
```

Cole o texto inteiro no secret. O workflow `.github/workflows/build.yml`
escreve o `.pfx` em `%RUNNER_TEMP%`, assina os binários com `Windows/sign.ps1`,
verifica as assinaturas e remove o certificado temporário ao final. Sem os
secrets, o job continua normalmente e publica binários não assinados.

> Certificados EV em token não podem ser exportados para `.pfx`. Nesse caso, use
> um **self-hosted runner** com o token conectado, instale o certificado do token
> no repositório de certificados do usuário e configure o secret
> `SIGNING_CERT_SHA1` com o thumbprint — o script aceita esse modo.

## Teste local sem certificado público

Para validar o fluxo nesta máquina, use `Windows/sign_local_test.ps1`: ele cria um
certificado autoassinado, confia nele somente no usuário atual, assina os
instaladores e mostra o status. **Isso não elimina o SmartScreen para outras
pessoas** — serve apenas para teste.

```powershell
powershell -ExecutionPolicy Bypass -File Windows\sign_local_test.ps1
```

Para desfazer (remove o certificado dos repositórios `My`, `Root` e
`TrustedPublisher` do usuário atual):

```powershell
powershell -ExecutionPolicy Bypass -File Windows\sign_local_test.ps1 -Remover
```

## Assinar localmente

Se `signtool.exe` não estiver no PATH, instale o Windows SDK
(`winget search Microsoft.WindowsSDK` para ver a versão disponível). O script
também procura automaticamente nas pastas `Windows Kits\10\bin\*\x64` e
`Windows Kits\11\bin\*\x64`.

Com `.pfx`:

```powershell
powershell -ExecutionPolicy Bypass -File Windows\sign.ps1 `
  -PfxPath "C:\caminho\cert.pfx" -Password "senha-do-certificado"
```

Com certificado já instalado (token EV):

```powershell
powershell -ExecutionPolicy Bypass -File Windows\sign.ps1 `
  -Thumbprint "A1B2C3D4E5F6..."
```

Também funcionam as variáveis `SIGNING_CERT_PATH`, `SIGNING_CERT_PASSWORD` e
`SIGNING_CERT_SHA1`. Por padrão é adicionado um carimbo do tempo RFC 3161 de
`http://timestamp.digicert.com`; use `-NoTimestamp` apenas em testes offline.
O timestamp é importante: mantém a assinatura válida mesmo depois que o
certificado expirar.

## Verificação

```powershell
Get-ChildItem Installer\output\*.exe, Installer\output\*.msi |
  ForEach-Object { Get-AuthenticodeSignature $_.FullName |
    Select-Object Path, Status, SignerCertificate }
```

O campo `Status` deve ser `Valid`. Para detalhes:

```powershell
signtool verify /pa /v "Installer\output\OpenTubeMP3-Setup.msi"
```

## Boas práticas

- Nunca commite o `.pfx`, a senha ou o base64 do certificado.
- Gere os instaladores e assine **por último**: recompilar depois de assinar
  invalida a assinatura. O CI já faz essa ordem.
- A assinatura prova procedência e integridade, não que o software é seguro.
  Confira sempre o hash/SHA e o repositório de origem.
- Se o aviso do SmartScreen persistir com EV, abra um ticket de reputação na
  Microsoft Defender SmartScreen.
