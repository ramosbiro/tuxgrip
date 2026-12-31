# TuxGrip: como é feito

[English](TECHNOLOGY.md) · [Voltar ao README](README.pt-BR.md)

O TuxGrip testa, ajusta e calibra os controles embutidos de portáteis de jogos com Linux, sobre um desenho do próprio aparelho. A parte difícil é que os relatórios brutos de entrada e os ajustes do driver pertencem ao root, enquanto a interface é uma página web. O projeto une os dois sem dar à página, nem ao programa que a serve, poder de administrador além de uma lista fechada de ajustes.

Este documento descreve a versão 0.1.2, uma beta.

## Stack

| Camada | Tecnologia | Por que foi escolhida |
|---|---|---|
| Programa | Python 3.10 ou mais novo, só com a biblioteca padrão | Já existe nos sistemas de destino; nada para compilar |
| Entrada do controle | hidraw, relatórios de 64 bytes | Reúne botões traseiros, roda, touchpad e os dois sensores de movimento |
| Ajustes | Arquivos do driver HID do Legion Go em sysfs | O driver do kernel valida e conversa com o hardware |
| Permissões | polkit e um auxiliar pequeno | Só o auxiliar roda como root, e só para a sessão local ativa |
| Orientação | Filtro de Mahony em Python puro | Une giroscópio e acelerômetro com pouco código e sem dependência |
| Transporte | Servidor HTTP local e Server-Sent Events | Fluxo de mão única e baixa latência, sem biblioteca nos dois lados |
| Interface | HTML, CSS, JavaScript e SVG, sem framework | A mesma página roda na janela, no navegador e no site |
| Janela | GTK 3 e WebKitGTK, opcionais | Sem eles, a página abre no navegador padrão |
| Pacotes | deb, rpm e PKGBUILD | As famílias usadas em portáteis e computadores |

## Arquitetura

```mermaid
flowchart LR
  FW["Modelo no firmware (DMI)"] --> PROFILE["Perfil do aparelho (JSON)"]
  PROFILE --> SERVER["Servidor local (usuário)"]
  PROFILE --> HELPER["Auxiliar (root, polkit)"]
  HID["Controle (hidraw)"] -->|"relatórios de 64 bytes"| HELPER
  HELPER -->|"pipe, só leitura"| READER["Leitor e filtro de Mahony"]
  READER --> SERVER
  SERVER -->|"Server-Sent Events"| PAGE["Página: HTML e SVG"]
  PAGE -->|"nome e valor"| SERVER
  SERVER -->|"nome e valor"| HELPER
  HELPER --> SYSFS["Ajustes do driver (sysfs)"]
```

O programa lê o modelo no firmware e escolhe um perfil. O perfil indica o desenho, o leitor de relatórios, a interface do controle e cada ajuste com seu tipo. A página recebe esse estado e monta apenas os cartões que o aparelho e o kernel oferecem.

São dois processos. O primeiro roda como o usuário: serve a página, decodifica os relatórios e calcula a orientação. O segundo é o auxiliar, iniciado pelo polkit. Ele copia os relatórios de um controle para um pipe ou grava um ajuste, e nada além disso.

## Decisões de engenharia

**1. O auxiliar com privilégio nunca aceita um caminho.**
Problema: um programa de root que recebe "grave este valor neste arquivo" permite gravar em qualquer lugar. Solução: [`helper.py`](tuxgrip/helper.py) aceita apenas `read` ou `set NOME VALOR`. Caminhos, nomes e valores aceitos vêm do perfil instalado, escolhido pelo modelo que o firmware informa. Consequência: quem chama só consegue pedir o que o perfil já permite. Os arquivos instalados pertencem ao root, e por isso não existe instalação na pasta pessoal.

**2. A mesma validação dos dois lados.**
Problema: conferir só na interface não protege nada, e dois conjuntos de regras acabam divergindo. Solução: [`settings.py`](tuxgrip/settings.py) é usado pelo servidor e pelo auxiliar. Ele conhece cinco tipos: chave, escolha, faixa, cor e calibração. Nas escolhas, a lista aceita é lida do driver naquele momento. Consequência: um valor inválido é recusado antes do pedido de privilégio e de novo depois dele.

**3. Um aparelho novo é dado, não código.**
Problema: cada portátil tem outros botões, drivers e ajustes. Solução: um [perfil em JSON](tuxgrip/devices/legion-go.json) e um desenho em SVG descrevem o modelo. No SVG, cada botão leva o nome usado pelo leitor. Consequência: um modelo com formato de relatório já conhecido não exige mudança no programa. Um formato novo exige um [módulo leitor](tuxgrip/legion_go.py).

**4. O processo do root termina sozinho.**
Problema: o programa roda como o usuário e não pode encerrar um processo do root quando a janela fecha. Solução: o auxiliar observa a própria saída e termina quando ninguém mais a lê. Consequência: nenhum processo com privilégio fica para trás, e não é preciso outra permissão para encerrá-lo.

**5. Botões na hora, sensores a 60 Hz.**
Problema: os sensores de movimento mudam a cada relatório, e enviar todos sobrecarregaria a página. Solução: [`server.py`](tuxgrip/server.py) compara o evento sem o giroscópio. Uma mudança em botão, analógico ou gatilho é enviada na hora; quando só os sensores mudaram, o limite é de 60 atualizações por segundo. Consequência: toques rápidos não se perdem e a página desenha menos.

**6. Correções tiradas do comportamento do hardware.**
Problema: um gatilho apertado até o fim move um pouco o analógico ao lado, e a roda pode enviar um eco no sentido contrário. Solução: o leitor ignora movimentos pequenos do analógico enquanto o gatilho está apertado, e conta apenas o primeiro valor da roda depois de um repouso. Consequência: o teste ao vivo mostra o que a pessoa fez. Cada caso tem um teste.

**7. Orientação que não deriva em repouso.**
Problema: um giroscópio sozinho acumula erro. Solução: [`orientation.py`](tuxgrip/orientation.py) mede o desvio nos primeiros 0,8 s de repouso e o refina a cada novo repouso. O acelerômetro corrige a inclinação, exceto quando o aparelho é sacudido. Consequência: um teste automatizado gira o sensor simulado em 90 graus e aceita erro de até 1,5 grau.

## Números

Medidos no repositório, na versão 0.1.2.

| O que foi contado | Valor |
|---|---|
| Módulos Python em `tuxgrip/` | 8 |
| Linhas de Python em `tuxgrip/` | 556 |
| Linhas de JavaScript, HTML e CSS em `tuxgrip/web/` | 356 |
| Testes automatizados executados por `make check` | 15 |
| Ajustes descritos no perfil do Legion Go | 20 |
| Idiomas da interface | 3 |
| Dependências obrigatórias de Python fora da biblioteca padrão | 0 |

## Qualidade e publicação

- Os testes usam um driver feito de arquivos comuns e relatórios artificiais. Cobrem detecção, valores aceitos e recusados, decodificação, orientação, o token de acesso e o fluxo de eventos.
- A CI roda os testes em Python 3.10, 3.12 e 3.14, e confere se a página do site é igual à do programa.
- Uma tag de versão gera os pacotes deb e rpm e os publica com um arquivo `SHA256SUMS` e as notas do changelog.
- `tuxgrip --demo` simula o aparelho na página, e `tuxgrip --doctor` mostra os dados necessários para um relato.
- Não há atualização automática: as versões novas são instaladas manualmente.

## Privacidade e segurança

- O programa não coleta nada e não usa a internet. Links externos abrem no navegador do sistema.
- O servidor escuta apenas em `127.0.0.1`, em uma porta escolhida a cada início. Cada pedido à interface do programa exige um token aleatório e o nome de host esperado.
- A página tem uma Content Security Policy que só permite os próprios arquivos.
- O polkit libera o auxiliar sem senha para a sessão local ativa, e o nega a sessões inativas e remotas. É a permissão necessária para ler o controle e gravar os ajustes.
- Os relatórios de entrada são abertos somente para leitura.

Veja em [SECURITY.md](SECURITY.md) a política e a forma de relatar um problema.

## Limites conhecidos

- Só o primeiro Lenovo Legion Go (Z1 Extreme, modelo 83E1) tem perfil. Outros modelos estão planejados.
- Não há registro de teste da versão publicada em um Legion Go real. O que foi testado está em [TESTED.md](docs/TESTED.md): a ferramenta particular que deu origem ao programa, no aparelho, e a versão 0.1.0 com um aparelho simulado.
- Os ajustes dependem do driver do Legion Go do kernel OGC. Sem ele, esses cartões não aparecem.
- A rotação horizontal não tem referência absoluta, porque os sensores usados não incluem bússola.
- Os pacotes não têm assinatura própria; o `SHA256SUMS` permite conferir o download.

## Licença e créditos

- TuxGrip: [GPL-3.0-or-later](LICENSE).
- [InputPlumber](https://github.com/ShadowBlip/InputPlumber) (GPL-3.0, conforme anotado no código): o significado dos bits do relatório e a escala do giroscópio foram aprendidos com ele. O código daqui é uma implementação separada.
- GTK 3, WebKitGTK, PyGObject e polkit são usados a partir do sistema e não são distribuídos com o projeto.
- O site usa as fontes Unbounded e Instrument Sans, [SIL Open Font License 1.1](docs/fontes). O programa em si não inclui fonte.

Projeto independente, sem vínculo com fabricantes.
