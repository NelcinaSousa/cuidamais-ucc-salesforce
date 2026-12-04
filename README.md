# CuidaMais UCC — Gestão de utentes em Salesforce

App Lightning que digitaliza a admissão, as avaliações clínicas, o Plano Individual de Intervenção (PII) e o registo de quedas numa Unidade de Cuidados Continuados, com **6 fluxos declarativos**, 8 regras de validação, 6 relatórios e um dashboard para a direção — **sem código Apex**.

**Autora:** [Gardênia Sousa](https://www.linkedin.com/in/gardenia-sousa-0002203ba/) · Salesforce Administrator Júnior · Licenciada em Biologia · Estudante de Enfermagem (3.º ano)

Portefólio visual: [Canva](https://www.canva.com/d/hRyY7nFlgp30WnP) · Projeto irmão: [Clínica Mais Saúde](https://github.com/NelcinaSousa/clinica-mais-saude-salesforce)

> **Todos os dados deste projeto são fictícios.** Nomes, números de utente SNS (900000001…) e contactos foram inventados para demonstração. Não foi utilizado qualquer dado real de utentes. Os dados de saúde são categoria especial no **RGPD** (art. 9.º); ver a [secção sobre proteção de dados](#proteção-de-dados-rgpd).

Implementado e testado numa Trailhead Playground (30 de novembro de 2026): **97/97 componentes** instalados, incluindo os 6 fluxos ativos.

---

## Contexto

As Unidades de Cuidados Continuados de Longa Duração integram a Rede Nacional de Cuidados Continuados Integrados (RNCCI). Recebem pessoas com dependência que precisam de cuidados de saúde e de apoio social prolongados.

A partir do conhecimento do circuito real destas unidades, o projeto responde a problemas frequentes no terreno:

| Problema | Consequência |
|---|---|
| Avaliações iniciais (Barthel, risco de queda, úlceras por pressão) em papel ou em folhas soltas | Atrasos e avaliações esquecidas nas primeiras 48 horas |
| Quedas e incidentes registados de forma heterogénea | Dificuldade em perceber padrões (onde, quando, quem) |
| Revisão do Plano Individual de Intervenção (PII) depende da memória da equipa | Planos desatualizados |
| Preparação da alta começa tarde | Família e cuidadores pouco preparados |
| Falta de visão global (ocupação, dependência, ocorrências) | Decisões da direção sem dados |

O objetivo é uma app simples, segura e fácil de usar: um prontuário 360° por utente, automações na admissão e nos alertas, registo rápido de quedas e um dashboard de gestão.

---

## Modelo de dados

Quatro objetos personalizados. Os três objetos filhos ligam-se ao Utente por **master-detail** (a segurança e a eliminação seguem o utente e permitem campos *roll-up*). Usam-se também os objetos standard **Task** e **User**.

![Modelo de dados](images/modelo-de-dados.png)

```mermaid
erDiagram
    UTENTE ||--o{ PLANO_INDIVIDUAL_INTERVENCAO : "master-detail"
    UTENTE ||--o{ AVALIACAO : "master-detail"
    UTENTE ||--o{ OCORRENCIA : "master-detail"
    UTENTE ||--o{ TASK : "atividades"
    USER ||--o{ PLANO_INDIVIDUAL_INTERVENCAO : "responsavel (lookup)"
    UTENTE {
        Text Name "Nome do Utente"
        Text Numero_Processo__c "ID externo, unico"
        Text Numero_SNS__c "9 digitos"
        Picklist Estado__c "Em avaliacao, Internado, Alta, Obito, Transferido"
        Picklist Nivel_Dependencia__c "atualizado pelo fluxo"
        Date Data_Admissao__c
        Date Data_Prevista_Alta__c
        Formula Idade__c
        Formula Dias_Internamento__c
        Rollup Total_Quedas__c
        Rollup Data_Ultima_Avaliacao__c
        Checkbox Requer_Atencao__c
        Checkbox Consentimento_RGPD__c
    }
    PLANO_INDIVIDUAL_INTERVENCAO {
        AutoNumber Name "PII-0000"
        Picklist Estado__c "Rascunho, Em vigor, Em revisao, Encerrado"
        Date Data_Inicio__c
        Date Data_Proxima_Revisao__c "admissao + 90 dias"
        Formula Revisao_Em_Atraso__c
    }
    AVALIACAO {
        AutoNumber Name "AV-0000"
        Picklist Tipo_Avaliacao__c "Barthel, Morse, Braden"
        Date Data_Avaliacao__c
        Number Pontuacao__c
        Formula Classificacao__c
        Formula Risco_Elevado__c
    }
    OCORRENCIA {
        AutoNumber Name "OC-0000"
        Picklist Tipo__c "Queda, Ulcera, Erro de medicacao, Agitacao, Outro"
        DateTime Data_Hora__c
        Picklist Gravidade__c
        Picklist Local__c
        Checkbox Medico_Informado__c
    }
```

### `Utente__c` — Utente

| Rótulo (pt-PT) | API Name | Tipo | Notas |
|---|---|---|---|
| Nome do Utente | `Name` | Texto(80) | Campo de nome |
| N.º de Processo | `Numero_Processo__c` | Texto(20) | **ID externo, único** — usado na importação |
| N.º de Utente SNS | `Numero_SNS__c` | Texto(9) | Regra de validação: 9 dígitos |
| Data de Nascimento | `Data_Nascimento__c` | Data | |
| Sexo | `Sexo__c` | Lista de opções | Feminino / Masculino / Outro |
| Data de Admissão | `Data_Admissao__c` | Data | Obrigatório |
| Data Prevista de Alta | `Data_Prevista_Alta__c` | Data | |
| Data de Alta / Saída | `Data_Alta__c` | Data | Obrigatória nos estados finais |
| Estado | `Estado__c` | Lista de opções | Em avaliação · Internado · Alta · Óbito · Transferido |
| Tipologia RNCCI | `Tipologia__c` | Lista de opções | ULDM · UMDR · UC |
| Nível de Dependência | `Nivel_Dependencia__c` | Lista de opções | Atualizado pelo fluxo (Barthel) |
| Quarto / Cama | `Quarto_Cama__c` | Texto(20) | |
| Familiar de Referência / Contacto / Email | `Familiar_Referencia__c`, `Contacto_Familiar__c`, `Email_Familiar__c` | Texto / Telefone / Email | |
| Requer Atenção / Motivo do Alerta | `Requer_Atencao__c`, `Motivo_Alerta__c` | Caixa de verificação / Área de texto | Preenchidos por Flow |
| Último Score de Barthel | `Ultimo_Score_Barthel__c` | Número | Preenchido por Flow |
| Consentimento RGPD | `Consentimento_RGPD__c` | Caixa de verificação | |
| Idade | `Idade__c` | Fórmula | A partir da data de nascimento |
| Dias de Internamento | `Dias_Internamento__c` | Fórmula | Até à alta ou até hoje |
| Dias até Alta Prevista | `Dias_Ate_Alta_Prevista__c` | Fórmula | |
| Total de Ocorrências / Total de Quedas | `Total_Ocorrencias__c`, `Total_Quedas__c` | Roll-up COUNT | Quedas com filtro Tipo = Queda |
| Data da Última Avaliação | `Data_Ultima_Avaliacao__c` | Roll-up MAX | |

### `Plano_Individual_Intervencao__c` — PII

N.º automático `PII-{0000}`; master-detail para o Utente; estado (Rascunho, Em vigor, Em revisão, Encerrado); datas de início e da próxima revisão (admissão + 90 dias, definida por Flow); responsável (lookup para User); diagnóstico de necessidades, objetivos e intervenções; fórmula **Revisão em Atraso**.

### `Avaliacao__c` — Avaliação

N.º automático `AV-{0000}`; tipo (Índice de Barthel, Escala de Morse, Escala de Braden); data (não futura); pontuação com limites por escala; avaliador (User); fórmulas **Classificação** e **Risco Elevado** (Barthel &lt; 40, Morse ≥ 51, Braden ≤ 16). Os pontos de corte são ilustrativos e, num contexto real, devem seguir o protocolo da unidade e as normas da DGS.

### `Ocorrencia__c` — Ocorrência

N.º automático `OC-{0000}`; tipo (Queda, Úlcera por pressão, Erro de medicação, Agitação, Outro); data/hora (não futura); gravidade e local; descrição e ações imediatas; médico/enfermeiro informado e família informada. Uma regra exige informar a equipa em dano moderado ou grave.

---

## Automações (6 Flows)

Todos os fluxos foram construídos no **Flow Builder**, estão ativos no repositório e foram testados na org.

| # | Fluxo (API Name) | Tipo | O que faz |
|---|---|---|---|
| 01 | `Utente_Admissao_Criar_PII_Tarefas` | Record-triggered (after save) | Na criação de um utente com data de admissão e estado *Em avaliação* ou *Internado*, cria o PII em rascunho (revisão a 90 dias) e **3 tarefas** de avaliação inicial (Barthel, Morse e Braden) com prazo de 48 horas. |
| 02 | `Avaliacao_Alerta_Risco` | Record-triggered (after save) | Se a avaliação for Barthel, atualiza o nível de dependência do utente. Se o risco for elevado: sinaliza o utente, cria tarefa para a enfermagem e envia um e-mail de alerta. |
| 03a | `PII_Lembrete_Revisao_90_Dias` | Schedule-triggered (diário, 07:00) | Para PII *Em vigor*: 7 dias antes da revisão, tarefa ao gestor de caso; no dia, o estado passa a *Em revisão*. |
| 03b | `Utente_Alerta_Alta_Proxima` | Schedule-triggered (diário, 07:15) | Para utentes *Internados*, 7 dias antes da alta prevista: tarefa «Preparar alta» com checklist. |
| 04 | `Registo_Rapido_Ocorrencia` | Screen Flow (Quick Action) | Formulário na página do utente para registar uma queda ou outra ocorrência em menos de um minuto, com ecrã de erro amigável (*fault path*). |
| 05 | `Ocorrencia_Queda_Sinalizar_Utente` | Record-triggered (after save) | Se o tipo for Queda: sinaliza o utente (*Requer Atenção*) e cria tarefa para reavaliar a Escala de Morse em 24 horas. Funciona quer a ocorrência venha do ecrã, da importação ou da API. |

![Arquitetura da solução](images/arquitetura.png)

![Fluxo de admissão](images/fluxo-admissao.png)

![Fluxo de avaliação e alerta](images/fluxo-avaliacao.png)

![Fluxos agendados](images/fluxos-agendados.png)

![Registo de ocorrência e queda](images/fluxo-ocorrencia.png)

**Nota:** o destinatário do e-mail de alerta está na variável `varEmailEnfermagem` (valor de demonstração `alertas@example.com`). Depois de instalar, altere este valor no Flow Builder para o endereço da equipa.

Há **8 regras de validação**: datas coerentes (alta prevista após a admissão, data de saída obrigatória nos estados finais, datas não futuras), N.º SNS com 9 dígitos, pontuação dentro da escala, revisão do PII após o início, e dever de informar a equipa em dano moderado ou grave.

---

## Relatórios e dashboard

Pasta **CuidaMais** · dashboard **«CuidaMais — Visão da Direção»** (6 componentes):

| Relatório | Conteúdo |
|---|---|
| Ocupação atual | Utentes internados, agrupados por tipologia RNCCI |
| Utentes por nível de dependência | Internados, gráfico de donut |
| Ocorrências por mês | Últimos 12 meses, barras empilhadas por tipo |
| Quedas por local | Só quedas, barras horizontais |
| Avaliações com risco elevado | Últimos 90 dias, por tipo de escala |
| Utentes que requerem atenção | Tabela de acompanhamento |

Na primeira abertura do dashboard, clique em **Atualizar**.

**Interface:** app Lightning *CuidaMais UCC*; página de registo do utente com Path («Percurso do Utente»), aviso vermelho condicional quando *Requer Atenção* está ativo, e o botão **Registar Ocorrência**; 7 list views (internados, que requerem atenção, alta prevista nos próximos 7 dias, PII em vigor, avaliações com risco elevado, quedas este mês); conjunto de permissões `CuidaMais_Equipa_Clinica`.

---

## Funcionalidades Salesforce utilizadas

Custom Objects, Custom Fields, Master-Detail Relationships, Lookup Relationships, External ID, Roll-Up Summary Fields, Formula Fields, Validation Rules, Flow Builder, Record-Triggered Flows, Scheduled Flows, Screen Flows, Fault Paths, Lightning App Builder, Lightning Record Pages, Dynamic Visibility, Path, Quick Actions, List Views, Permission Sets, Field-Level Security, Reports, Dashboards, Salesforce CLI, Salesforce DX, Data Import Tree.

---

## Como instalar (Salesforce CLI)

Pré-requisitos: [Salesforce CLI](https://developer.salesforce.com/tools/salesforcecli) e uma org gratuita [Developer Edition](https://developer.salesforce.com/signup) ou uma Trailhead Playground. (Opcional) em Setup, *Deliverability* → nível de acesso **All email**, para o alerta do Fluxo 02.

```bash
sf org login web --alias cuidamais
bash scripts/deploy.sh cuidamais
```

O script faz o *deploy* dos metadados (`manifest/package.xml`), atribui o conjunto de permissões, importa os dados fictícios em `data/tree/` e ajusta temporariamente o utilizador de execução do dashboard (no repositório está o marcador `user@example.com`).

Instalação manual equivalente:

```bash
sf org login web --alias cuidamais
sf project deploy start --manifest manifest/package.xml --target-org cuidamais
sf org assign permset --name CuidaMais_Equipa_Clinica --target-org cuidamais
sf data import tree --plan data/tree/plano-importacao.json --target-org cuidamais
```

Antes de um *deploy* manual do dashboard, substitua `user@example.com` no ficheiro do dashboard pelo username da org, ou use o script acima.

---

## Testes na org

Em 30 de novembro de 2026 (API 68.0):

- *Deploy* final: **97/97 componentes** (4 objetos, 49 campos, 8 regras de validação, 7 list views, 6 fluxos ativos, layouts, página Lightning, Path, Quick Action, app, permission set, 6 relatórios e 1 dashboard).
- Importação: 10 utentes, 13 avaliações e 7 ocorrências; o Fluxo 01 criou 10 PII e 30 tarefas de avaliação inicial; fórmulas e *roll-ups* confirmados.
- Testes de ponta a ponta (registos com o prefixo «TESTE»): admissão cria PII e 3 tarefas; Barthel de 25 sinaliza dependência severa e cria tarefa; Morse sem risco não sinaliza; queda sinaliza o utente e pede reavaliação Morse; 4 regras de validação bloquearam operações inválidas com mensagens em pt-PT; os 6 relatórios foram executados pela Analytics API.
- Limitação: o e-mail de alerta é enviado, mas em teste foi para a pasta de *spam* (remetente da org). Os fluxos agendados ficam ativos e não se disparam a pedido.

---

## Proteção de dados (RGPD)

Este repositório é um **exercício de aprendizagem e portefólio**, não um sistema clínico certificado.

- Apenas **dados fictícios** em ambiente de demonstração — nunca copiar dados reais para uma Developer Edition.
- **Minimização:** o modelo não inclui diagnósticos detalhados nem medicação.
- **Controlo de acessos:** em produção, *Organization-Wide Defaults* do Utente em Privado, conjuntos de permissões e *Field-Level Security* para campos sensíveis (por exemplo o N.º SNS).
- Campo `Consentimento_RGPD__c` como lembrete de informação ao utente ou representante; definição de prazos de conservação.
- Os e-mails automáticos devem evitar dados clínicos desnecessários; preferir notificações dentro da plataforma.
- Numa implementação real: Encarregado de Proteção de Dados, avaliação de impacto, e, se justificado, Salesforce Shield (monitorização, histórico alargado, encriptação de plataforma).

---

## Estrutura do repositório

```
force-app/main/default/   objetos, fluxos, layouts, flexipage, Path, Quick Action,
                          relatórios, dashboard, app, separadores, permission set
scripts/                  deploy.sh e geradores Python (opcionais)
data/                     dados fictícios (CSV + plano para sf data import tree)
images/                   diagramas da arquitetura, do modelo e dos fluxos
docs/diagramas/           fontes Mermaid (.mmd) dos diagramas
manifest/ · config/       package.xml e definição de scratch org
sfdx-project.json
```

Os scripts `gerar_*.py` podem voltar a gerar metadados, se for preciso alterar o modelo; a versão instalável é a que está em `force-app/`.
