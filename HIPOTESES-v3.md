# Hipóteses pré-registradas, versão v3

Versão: v3  
Data de registro: 2 de dezembro de 2026  
Estado: registrada antes de qualquer contagem do braço `pt_abreviado` ou do léxico de abreviações, e antes de qualquer chamada de modelo para H10.

Não edite mapa, limiares nem regras depois que existir resultado em `benchmarks/results/` para esta versão. Um ajuste entra em `HIPOTESES-v4.md`. O v0, o v1 e o v2 não são reabertos aqui.

Este arquivo deve entrar num commit anterior ao commit do primeiro resultado da v3, para o histórico do git provar a ordem.

## Recorte

A v3 pergunta se abreviar palavras comuns da escrita informal (“vc”, “q”, “pfv”) muda a contagem de tokens e a compreensão do pedido. Não é sinônimo de termo técnico: a abreviação troca a grafia de palavra funcional ou de cortesia, sem trocar o conceito. Ainda assim, a hipótese não autoriza recomendar abreviação. Ela só mede.

Três objetos:

1. **Léxico de abreviações.** Pares completa/abreviada, contados isolados e no meio da frase. Descritivo, sem decisão. Cobre palavras que não aparecem nos prompts, como “quando”/“qd”.
2. **Braço `pt_abreviado`.** O `pt_coloquial` de cada um dos doze itens, com o mapa abaixo aplicado. Decide H9.
3. **Compreensão.** Respostas de modelo ao `pt_abreviado` e ao `pt_coloquial`. Decide H10.

## Mapa de abreviação

Aplicado só à instrução, só às palavras inteiras abaixo, sem diferenciar maiúscula da inicial, e nunca dentro de um marcador de `marcadores_pt`. A fonte e o rótulo não mudam.

| Forma completa | Forma abreviada |
| --- | --- |
| você | vc |
| vocês | vcs |
| que | q |
| por favor | pfv |
| obrigado, obrigada | obg |
| também | tb |
| tudo | td |
| porque | pq |
| para | pra |
| não | n |

O mapa e os pares do léxico ficam em `benchmarks/datasets/abreviacoes_v3.json`, registrado no mesmo commit que este arquivo. O script grava o hash dos dois junto com o resultado.

Regras de validação, conferidas pelo script antes de contar:

- todo marcador de `marcadores_pt` presente no `pt_coloquial` continua presente, sem alteração, no `pt_abreviado`;
- pelo menos uma substituição acontece em cada item; item sem substituição é relatado e entra na soma sem alteração;
- “não informado”, por ser resposta exata exigida, não é abreviado.

## H9 — Abreviação e tokens

No conjunto v3, a soma dos tokens do prompt completo `pt_abreviado` não é pelo menos 2% menor que a soma do `pt_coloquial` no `o200k_base`.

Redução igual ou superior a 2% recusa H9 neste conjunto. Redução menor, empate ou aumento é compatível com H9. O limiar repete o da H5 para os dois atalhos de grafia serem comparáveis. A instrução isolada, o `cl100k_base`, os tokenizadores de `poc/02_benchmark_modelos.py` e o `countTokens` do Gemini entram no relatório e não decidem.

## H10 — Abreviação e compreensão

Com o mesmo modelo, temperatura e número de repetições, as respostas ao `pt_abreviado` não têm média da nota automática da rubrica v0 maior que as respostas ao `pt_coloquial`, e não têm menos reprompts.

Desfecho primário: média da nota de `evaluation/automatico/checagem_v0.py`, de 0 a 10. Secundários: formato útil sem reprompt, número de reprompts e alucinação verificável. Diferença a favor do `pt_abreviado` nos dois primeiros recusa H10 neste conjunto. Não há limiar de diferença mínima e não há valor-p: com doze itens escritos pelo projeto, o desfecho é descritivo.

Modelo previsto: Gemini 3.8 Flash, no nível gratuito, com três repetições por item e braço. O texto enviado é só o dataset público. Trocar de modelo depois de ver resposta exige `HIPOTESES-v4.md`.

## O que a v3 não decide

- Se abreviar é boa prática. Mesmo compatível com H9 e H10, a v3 não autoriza recomendar a escrita abreviada.
- Compreensão humana. Quem lê o prompt depois, no time, não é medido aqui.
- Outras abreviações, gírias ou erros de digitação fora do mapa.
- Token de Claude ou Sabiá sem a contagem da API daquele modelo.
