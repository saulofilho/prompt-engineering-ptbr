# v3 — abreviações e tokens

Gerado por `poc/08_abreviacoes.py`. Não edite os números à mão.

Doze textos escritos para o estudo. Descreve este conjunto; não estima prompts reais e não mede compreensão (H10).

- Hipóteses v3: `df094707945a4465b9f5bdcb213a10e61110081dbc31de9c38bc1d89fa340783`
- Mapa e léxico: `5c7b0433f810124b4683bb9508d092cfa27d02b5f562086f01482e85bc2831b1`
- Dataset v0: `e8e0c771c7f49b117eb345e24e18f35f2a3418184e2f50cc46deadebb5606636`
- Encoding da decisão: `o200k_base`

## Decisão

H9, prompt completo, redução do `pt_abreviado` frente ao `pt_coloquial`: -0,1%. compatível com H9 neste conjunto.

Limiar registrado: redução de 2,0% ou mais recusa H9. Na instrução isolada, que não decide, a redução foi -0,2%. Os caracteres do prompt completo caíram 3,3%.

## Por tokenizador

Só `o200k_base` decide. Redução positiva quer dizer que o abreviado gastou menos.

| Tokenizador | Coloquial | Abreviado | Redução, completo | Redução, instrução |
| --- | ---: | ---: | ---: | ---: |
| GPT-4o / GPT-4.1 | 1153 | 1154 | -0,1% | -0,2% |
| GPT-4 / GPT-3.5 | 1346 | 1344 | 0,1% | 0,3% |
| GPT-OSS | — | — | não medido | falha ao carregar (RuntimeError) |
| Llama 3.2 | 1345 | 1343 | 0,1% | 0,3% |
| Llama 4 | 1156 | 1156 | 0,0% | 0,0% |
| Gemma 3 | 1228 | 1234 | -0,5% | -0,9% |
| Qwen 3 | 1372 | 1370 | 0,1% | 0,3% |
| DeepSeek V3 | 1361 | 1362 | -0,1% | -0,1% |
| Mistral Nemo | 1277 | 1280 | -0,2% | -0,4% |

O `countTokens` do Gemini, previsto no registro, não foi medido nesta execução.

## Por item, `o200k_base`, prompt completo

| Item | Trocas | Coloquial | Abreviado | Diferença |
| --- | ---: | ---: | ---: | ---: |
| resumo-chamados | 6 | 128 | 128 | +0 |
| resumo-ata | 7 | 117 | 117 | +0 |
| extrair-chamado | 4 | 92 | 93 | +1 |
| extrair-cobranca | 5 | 101 | 101 | +0 |
| classificar-avaliacoes | 2 | 81 | 81 | +0 |
| classificar-incidentes | 4 | 110 | 110 | +0 |
| codigo-media-movel | 5 | 77 | 77 | +0 |
| codigo-validar-cpf | 3 | 75 | 75 | +0 |
| escolher-fornecedor | 4 | 121 | 121 | +0 |
| verificar-prazo | 2 | 81 | 81 | +0 |
| qa-abertura | 4 | 79 | 79 | +0 |
| qa-tarifa | 2 | 91 | 91 | +0 |

## Léxico

Tokens de cada forma no meio da frase, com o espaço que a precede. As peças são do `o200k_base`, separadas por `·`. As demais colunas são a diferença abreviada − completa em cada tokenizador: negativo quer dizer que a abreviação gastou menos.

| Completa | Abreviada | o200k completa | o200k abreviada | GPT-4 / GPT-3.5 | Llama 3.2 | Llama 4 | Gemma 3 | Qwen 3 | DeepSeek V3 | Mistral Nemo |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| você | vc |  você (1) |  vc (1) | +0 | +0 | +0 | +0 | +0 | +1 | +0 |
| vocês | vcs |  vocês (1) |  vcs (1) | +0 | +0 | +1 | +1 | +0 | +0 | +1 |
| quando | qd |  quando (1) |  q · d (2) | +1 | +1 | +1 | +1 | +1 | +1 | +1 |
| que | q |  que (1) |  q (1) | +0 | +0 | +0 | +0 | +0 | +0 | +0 |
| porque | pq |  porque (1) |  pq (1) | +0 | +0 | +0 | +0 | +0 | +0 | +1 |
| por favor | pfv |  por ·  favor (2) |  pf · v (2) | +0 | +0 | +0 | +0 | +0 | +0 | +0 |
| obrigado | obg |  obrigado (1) |  ob · g (2) | +0 | +0 | +0 | +1 | +0 | +0 | +0 |
| também | tb |  também (1) |  tb (1) | +0 | +0 | +0 | +0 | +0 | +0 | +0 |
| tudo | td |  tudo (1) |  td (1) | +0 | +0 | +0 | +0 | +0 | +0 | +0 |
| para | pra |  para (1) |  pra (1) | +0 | +0 | +0 | +0 | +0 | +0 | +0 |
| não | n |  não (1) |  n (1) | +0 | +0 | +0 | +0 | +0 | +0 | +0 |
| beleza | blz |  beleza (1) |  bl · z (2) | +0 | +0 | +1 | +1 | +0 | +0 | +0 |
| mensagem | msg |  mensagem (1) |  msg (1) | +0 | +0 | +0 | +0 | +0 | -1 | +0 |
| hoje | hj |  hoje (1) |  hj (1) | +0 | +0 | +0 | +0 | +0 | +0 | +0 |
| depois | dps |  depois (1) |  d · ps (2) | +0 | +0 | +0 | +1 | +0 | +0 | +1 |
| comigo | cmg |  comigo (1) |  cm · g (2) | +0 | +0 | +0 | +1 | +0 | +0 | +1 |
| mesmo | msm |  mesmo (1) |  msm (1) | +0 | +0 | +1 | +1 | +0 | +1 | +1 |
| qualquer | qlq |  qualquer (1) |  q · l · q (3) | +1 | +1 | +1 | +2 | +1 | +2 | +2 |
| valeu | vlw |  vale · u (2) |  vl · w (2) | +0 | +0 | +0 | +0 | +0 | +0 | +0 |
| abraços | abs |  abra · ços (2) |  abs (1) | -2 | -2 | -1 | -1 | -2 | -2 | -1 |

## O braço abreviado

Cada instrução `pt_coloquial` com o mapa aplicado. Os marcadores de critério ficam intactos.

**resumo-chamados** (6 trocas): Oi, td bem? Será q vc poderia, pfv, me ajudar com uma coisa? Eu queria q vc resumisse esse texto em 5 tópicos. Cada tópico precisa ser uma frase de no máximo 20 palavras. Escreve a resposta em português brasileiro, tá bom? Desde já agradeço!

**resumo-ata** (7 trocas): Gente, desculpa incomodar, mas será q dava pra vc resumir esse texto em 4 frases? Eu preciso q cada frase tenha no máximo 30 palavras. E a resposta tem q ser em português brasileiro, pfv, se n for pedir demais. Valeu mesmo!

**extrair-chamado** (4 trocas): Oi! Vc consegue, pfv, extrair desse texto os campos cliente, pedido, problema e prazo? Eu queria a resposta num único objeto JSON, sem texto extra, e com os valores em português brasileiro. Obg, vc me salva!

**extrair-cobranca** (5 trocas): Será q vc podia dar uma olhada e extrair os campos numero, credor, vencimento e valor? Queria um único objeto JSON, sem texto extra, e q vc copie os valores como estão no texto, pfv. Brigado!

**classificar-avaliacoes** (2 trocas): Ei, vc pode classificar cada item como positivo, neutro ou negativo, pfv? Eu queria um array JSON de três objetos com os campos id e classe, sem texto extra. Valeu!

**classificar-incidentes** (4 trocas): Vc consegue classificar cada frase como P1, P2 ou P3, pfv? Usa estas definições: P1: serviço indisponível pra muitos clientes. P2: atraso relevante com contorno. P3: defeito localizado. Eu queria um array JSON de objetos com os campos id e prioridade, sem texto extra. Obg!

**codigo-media-movel** (5 trocas): Oi, será q vc pode escrever a função Python media_movel(values: list[float], janela: int) -> list[float]? A janela é fixa de 3 posições. Devolve somente o código, pfv, e n explica. Obg!

**codigo-validar-cpf** (3 trocas): Vc poderia escrever a função Python cpf_valido(numero: str) -> bool q confere os dígitos verificadores do CPF, pfv? Rejeite formato inválido, inclua dois testes com assert e devolva somente o código. Valeu!

**escolher-fornecedor** (4 trocas): Então, eu queria q vc escolhesse um fornecedor, pfv, A ou B, uma escolha só. Justifica em no máximo 4 linhas, a resposta em português brasileiro, e usa apenas os dados do texto, tá? Obg desde já!

**verificar-prazo** (2 trocas): Com base só no texto, vc consegue me dizer se a entrega foi no prazo ou fora do prazo? Se faltar dado, responde exatamente: não informado. Queria uma frase só, em português brasileiro, pfv!

**qa-abertura** (4 trocas): Oi, com base apenas no texto, será q a loja abre em 12 de outubro? Se o texto n informar, responde exatamente: não informado. Me manda uma frase, em português brasileiro, pfv. Obg!

**qa-tarifa** (2 trocas): Ei, com base apenas no texto, qual é o valor da transferência pra outra titularidade no plano Anual? Se o texto n informar, responde exatamente: não informado. em uma frase, em português brasileiro, por gentileza!

## Leitura que este arquivo não autoriza

- Não autoriza recomendar abreviação. A compreensão é a H10 e não foi medida.
- Não autoriza transportar a redução para outro corpus, outro tokenizador ou prompts longos, em que a instrução pesa menos.
- Não mede quem lê o prompt depois, no time.

