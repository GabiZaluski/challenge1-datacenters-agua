# Como Contribuir (Guia Rápido da Equipe)

> Guia pensado para toda a equipe (inclusive quem **não é de TI**) resolver os cartões do projeto usando IA como copiloto, sem risco de quebrar a versão oficial (`main`).

**Quadro de tarefas (Issues):** https://github.com/GabiZaluski/challenge1-datacenters-agua/issues  
**Marcos do projeto:** MVP completo em **14/12/2026** · Entrega final em **18/12/2026**

---

## Passo a passo em 4 etapas

### 1. Escolha um cartão no GitHub
1. Abra a aba [Issues](https://github.com/GabiZaluski/challenge1-datacenters-agua/issues) do repositório.
2. Escolha um cartão livre (olhe a etiqueta de prioridade e se ele não depende de outro cartão ainda aberto).
3. Comente **"Peguei!"** no cartão para ninguém fazer trabalho repetido.

---

### 2. Copie o cartão e cole na sua IA

#### Opção A — Você usa IA conectada à pasta do projeto *(Antigravity, Cursor, VS Code)*
Abra a pasta `challenge1-datacenters-agua` na sua ferramenta e cole o prompt abaixo (trocando `#NUMERO_DO_CARTAO` pelo número da issue, ex.: `#1`):

```text
Quero resolver o cartão abaixo do projeto challenge1-datacenters-agua.
Antes de fazer qualquer alteração:
1. Atualize a branch main e crie uma nova branch separada só para este cartão (NUNCA salve direto na main).
2. Leia primeiro os arquivos do repositório citados no cartão — não invente nenhum número nem dado.
3. Execute os passos do cartão e verifique cada item da lista "Critérios de aceite".
4. No final, me explique em linguagem simples o que você fez e abra um Pull Request (PR) no GitHub com "Closes #NUMERO_DO_CARTAO" na descrição para revisão.

[COLE AQUI O TÍTULO E O TEXTO COMPLETO DO CARTÃO]
```

#### Opção B — Você usa IA no navegador *(ChatGPT, Gemini, Claude web)*
Ótimo para tarefas de texto e apresentação (como `#5` Checklist para Prefeituras, `#9` Slides e `#10` Ensaio da Banca):

1. Copie o texto do cartão e cole na IA (anexe os arquivos `.md` que o cartão citar, se precisar).
2. Peça:
   > *"Resolva este cartão em linguagem simples, sem inventar nenhum número ou dado além do que está nos arquivos, e confira todos os critérios de aceite."*
3. Salve o resultado no Google Docs (ou cole o texto direto no comentário do cartão no GitHub) e avise no grupo para subirmos no repositório.

---

### 3. Faça uma conferência rápida com os seus olhos (2 minutos)
Mesmo sem ser de TI, confira antes de avisar:
- O resultado responde exatamente ao que o cartão pediu?
- A linguagem está clara e sem números inventados?
- Se gerou tabela ou gráfico, está fácil de ler?

---

### 4. Avise no grupo para revisão
Assim que a IA abrir o **Pull Request (PR)** (ou você colar o link/texto no cartão), mande no grupo:

> *"Fechei o cartão `#X`, está pronto para revisão!"*

A revisão técnica confere os critérios de aceite e faz o **merge** na `main`.

---

## Regras de ouro (para evitar dor de cabeça)
- **Nunca salve direto na `main`:** sempre trabalhe em uma *branch* separada + **Pull Request**.
- **Um cartão por vez:** cada Pull Request deve mexer apenas nos arquivos daquele cartão (evita conflitos entre colegas).
- **Não invente números:** todo dado técnico ou estatística precisa vir dos arquivos já auditados em `reports/` ou `docs/`.
