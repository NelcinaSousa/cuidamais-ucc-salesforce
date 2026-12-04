#!/usr/bin/env python3
"""Gera os metadados Salesforce (formato source / SFDX) do projeto CuidaMais UCC.
Executar a partir da raiz do projeto:  python3 scripts/gerar_metadata.py
"""
import os
from xml.sax.saxutils import escape

API = "62.0"
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "force-app", "main", "default")
NS = 'xmlns="http://soap.sforce.com/2006/04/metadata"'
HDR = '<?xml version="1.0" encoding="UTF-8"?>\n'


def w(path, content):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(HDR + content.strip() + "\n")


def e(s):
    return escape(str(s))

# ---------------------------------------------------------------- objetos

def obj(api, label, plural, name_label, name_type="Text", fmt=None, sharing="ReadWrite", desc=""):
    nf = f"<label>{e(name_label)}</label><trackHistory>false</trackHistory><type>{name_type}</type>"
    if name_type == "AutoNumber":
        nf = f"<displayFormat>{fmt}</displayFormat>" + nf.replace("<trackHistory>", "<startingNumber>1</startingNumber><trackHistory>", 1)
    overrides = ""
    if api == "Utente__c":  # página de registo Lightning personalizada como padrão da org (desktop)
        overrides = """
    <actionOverrides>
        <actionName>View</actionName>
        <content>Utente_Pagina_Registo</content>
        <formFactor>Large</formFactor>
        <skipRecordTypeSelect>false</skipRecordTypeSelect>
        <type>Flexipage</type>
    </actionOverrides>"""
    ext = "ControlledByParent" if sharing == "ControlledByParent" else "Private"
    w(f"objects/{api}/{api}.object-meta.xml", f"""
<CustomObject {NS}>{overrides}
    <deploymentStatus>Deployed</deploymentStatus>
    <description>{e(desc)}</description>
    <enableActivities>true</enableActivities>
    <enableBulkApi>true</enableBulkApi>
    <enableFeeds>false</enableFeeds>
    <enableHistory>true</enableHistory>
    <enableReports>true</enableReports>
    <enableSearch>true</enableSearch>
    <enableSharing>true</enableSharing>
    <enableStreamingApi>true</enableStreamingApi>
    <externalSharingModel>{ext}</externalSharingModel>
    <label>{e(label)}</label>
    <nameField>
        {nf}
    </nameField>
    <pluralLabel>{e(plural)}</pluralLabel>
    <sharingModel>{sharing}</sharingModel>
    <visibility>Public</visibility>
</CustomObject>""")


FIELDS = {}  # object -> list of (api, kind) para o permission set


def field(o, api, label, body, kind="edit", help_text=None, desc=None):
    FIELDS.setdefault(o, []).append((api, kind))
    extra = ""
    if desc:
        extra += f"\n    <description>{e(desc)}</description>"
    if help_text:
        extra += f"\n    <inlineHelpText>{e(help_text)}</inlineHelpText>"
    # a ordem dos elementos segue o padrão dos ficheiros obtidos via retrieve
    w(f"objects/{o}/fields/{api}.field-meta.xml", f"""
<CustomField {NS}>
    <fullName>{api}</fullName>{extra}
    <label>{e(label)}</label>
{body}
</CustomField>""")


def text(o, api, label, length=80, required=False, unique=False, external=False, **kw):
    body = ""
    if external:
        body += "    <externalId>true</externalId>\n"
    body += f"    <length>{length}</length>\n    <required>{str(required).lower()}</required>\n    <trackHistory>false</trackHistory>\n    <type>Text</type>\n    <unique>{str(unique).lower()}</unique>"
    field(o, api, label, body, "req" if required else "edit", **kw)


def longtext(o, api, label, length=32768, lines=5, **kw):
    field(o, api, label, f"    <length>{length}</length>\n    <trackHistory>false</trackHistory>\n    <type>LongTextArea</type>\n    <visibleLines>{lines}</visibleLines>", **kw)


def date(o, api, label, required=False, typ="Date", **kw):
    field(o, api, label, f"    <required>{str(required).lower()}</required>\n    <trackHistory>{'true' if typ=='Date' else 'false'}</trackHistory>\n    <type>{typ}</type>", "req" if required else "edit", **kw)


def number(o, api, label, precision=3, scale=0, **kw):
    field(o, api, label, f"    <precision>{precision}</precision>\n    <required>false</required>\n    <scale>{scale}</scale>\n    <trackHistory>false</trackHistory>\n    <type>Number</type>\n    <unique>false</unique>", **kw)


def checkbox(o, api, label, **kw):
    field(o, api, label, "    <defaultValue>false</defaultValue>\n    <trackHistory>false</trackHistory>\n    <type>Checkbox</type>", **kw)


def phone(o, api, label, **kw):
    field(o, api, label, "    <required>false</required>\n    <trackHistory>false</trackHistory>\n    <type>Phone</type>", **kw)


def email(o, api, label, **kw):
    field(o, api, label, "    <required>false</required>\n    <trackHistory>false</trackHistory>\n    <type>Email</type>\n    <unique>false</unique>", **kw)


def picklist(o, api, label, values, required=False, default=None, track=False, **kw):
    vals = ""
    for v, l in values:
        vals += f"""
            <value>
                <fullName>{e(v)}</fullName>
                <default>{'true' if v == default else 'false'}</default>
                <label>{e(l)}</label>
            </value>"""
    body = f"""    <required>{str(required).lower()}</required>
    <trackHistory>{str(track).lower()}</trackHistory>
    <type>Picklist</type>
    <valueSet>
        <restricted>true</restricted>
        <valueSetDefinition>
            <sorted>false</sorted>{vals}
        </valueSetDefinition>
    </valueSet>"""
    field(o, api, label, body, "req" if required else "edit", **kw)


def lookup_user(o, api, label, rel, **kw):
    field(o, api, label, f"""    <deleteConstraint>SetNull</deleteConstraint>
    <referenceTo>User</referenceTo>
    <relationshipName>{rel}</relationshipName>
    <required>false</required>
    <trackHistory>false</trackHistory>
    <type>Lookup</type>""", **kw)


def master_detail(o, api, label, parent, rel_label, rel_name, **kw):
    field(o, api, label, f"""    <referenceTo>{parent}</referenceTo>
    <relationshipLabel>{e(rel_label)}</relationshipLabel>
    <relationshipName>{rel_name}</relationshipName>
    <relationshipOrder>0</relationshipOrder>
    <reparentableMasterDetail>false</reparentableMasterDetail>
    <trackTrending>false</trackTrending>
    <type>MasterDetail</type>
    <writeRequiresMasterRead>false</writeRequiresMasterRead>""", "md", **kw)


def formula(o, api, label, expr, rtype="Number", precision=18, scale=0, **kw):
    body = f"    <formula>{e(expr)}</formula>\n    <formulaTreatBlanksAs>BlankAsZero</formulaTreatBlanksAs>\n"
    if rtype == "Number":
        body = f"    <formula>{e(expr)}</formula>\n    <formulaTreatBlanksAs>BlankAsBlank</formulaTreatBlanksAs>\n    <precision>{precision}</precision>\n    <scale>{scale}</scale>\n"
    elif rtype == "Text":
        body = f"    <formula>{e(expr)}</formula>\n    <formulaTreatBlanksAs>BlankAsZero</formulaTreatBlanksAs>\n"
    elif rtype == "Checkbox":
        body = f"    <formula>{e(expr)}</formula>\n    <formulaTreatBlanksAs>BlankAsZero</formulaTreatBlanksAs>\n"
    body += f"    <trackTrending>false</trackTrending>\n    <type>{rtype}</type>"
    if rtype == "Text":
        body += "\n    <unique>false</unique>"
    field(o, api, label, body, "ro", **kw)


def rollup(o, api, label, child, fk, op, summarized=None, filters=None, **kw):
    body = ""
    if summarized:
        body += f"    <summarizedField>{child}.{summarized}</summarizedField>\n"
    for f_, op_, v in (filters or []):
        body += f"    <summaryFilterItems>\n        <field>{child}.{f_}</field>\n        <operation>{op_}</operation>\n        <value>{e(v)}</value>\n    </summaryFilterItems>\n"
    body += f"    <summaryForeignKey>{child}.{fk}</summaryForeignKey>\n    <summaryOperation>{op}</summaryOperation>\n    <trackTrending>false</trackTrending>\n    <type>Summary</type>"
    field(o, api, label, body, "ro", **kw)


def vrule(o, name, desc, formula_, msg, field_=None):
    ef = f"\n    <errorDisplayField>{field_}</errorDisplayField>" if field_ else ""
    w(f"objects/{o}/validationRules/{name}.validationRule-meta.xml", f"""
<ValidationRule {NS}>
    <fullName>{name}</fullName>
    <active>true</active>
    <description>{e(desc)}</description>
    <errorConditionFormula>{e(formula_)}</errorConditionFormula>{ef}
    <errorMessage>{e(msg)}</errorMessage>
</ValidationRule>""")


def listview(o, name, label, columns, filters=(), scope="Everything"):
    cols = "".join(f"\n    <columns>{c}</columns>" for c in columns)
    fil = "".join(f"\n    <filters>\n        <field>{f_}</field>\n        <operation>{op}</operation>\n        <value>{e(v)}</value>\n    </filters>" for f_, op, v in filters)
    w(f"objects/{o}/listViews/{name}.listView-meta.xml", f"""
<ListView {NS}>
    <fullName>{name}</fullName>{cols}
    <filterScope>{scope}</filterScope>{fil}
    <label>{e(label)}</label>
</ListView>""")


# ---- Utente__c
U = "Utente__c"
obj(U, "Utente", "Utentes", "Nome do Utente",
    desc="Pessoa internada (ou em avaliação para internamento) na Unidade de Cuidados Continuados. Dados fictícios.")
text(U, "Numero_Processo__c", "N.º de Processo", 20, unique=True, external=True,
     help_text="Identificador interno do processo do utente na UCC (ID externo, usado na importação de dados).")
text(U, "Numero_SNS__c", "N.º de Utente SNS", 9, help_text="9 dígitos. Em ambiente de demonstração usar apenas números fictícios.")
date(U, "Data_Nascimento__c", "Data de Nascimento")
picklist(U, "Sexo__c", "Sexo", [("Feminino", "Feminino"), ("Masculino", "Masculino"), ("Outro", "Outro / Não especificado")])
date(U, "Data_Admissao__c", "Data de Admissão", required=True)
date(U, "Data_Prevista_Alta__c", "Data Prevista de Alta")
date(U, "Data_Alta__c", "Data de Alta / Saída", help_text="Preencher quando o estado é Alta, Óbito ou Transferido.")
picklist(U, "Estado__c", "Estado", [("Em_Avaliacao", "Em avaliação"), ("Internado", "Internado"), ("Alta", "Alta"),
                                    ("Obito", "Óbito"), ("Transferido", "Transferido")], required=True, default="Em_Avaliacao", track=True)
picklist(U, "Tipologia__c", "Tipologia RNCCI", [("ULDM", "Longa Duração e Manutenção (ULDM)"),
                                                 ("UMDR", "Média Duração e Reabilitação (UMDR)"),
                                                 ("UC", "Convalescença (UC)")], default="ULDM")
picklist(U, "Nivel_Dependencia__c", "Nível de Dependência", [("Independente", "Independente"), ("Ligeira", "Dependência ligeira"),
                                                              ("Moderada", "Dependência moderada"), ("Severa", "Dependência severa"),
                                                              ("Total", "Dependência total")], track=True,
         help_text="Atualizado automaticamente pelo fluxo a partir da última avaliação do Índice de Barthel.")
text(U, "Quarto_Cama__c", "Quarto / Cama", 20)
text(U, "Familiar_Referencia__c", "Familiar de Referência", 120)
phone(U, "Contacto_Familiar__c", "Contacto do Familiar")
email(U, "Email_Familiar__c", "Email do Familiar")
checkbox(U, "Requer_Atencao__c", "Requer Atenção", help_text="Assinalado automaticamente quando há risco elevado ou queda registada.")
longtext(U, "Motivo_Alerta__c", "Motivo do Alerta", 2000, 3)
number(U, "Ultimo_Score_Barthel__c", "Último Score de Barthel", 3, 0)
checkbox(U, "Consentimento_RGPD__c", "Consentimento RGPD", help_text="Consentimento/informação ao utente ou representante legal sobre o tratamento de dados.")
formula(U, "Idade__c", "Idade", "IF(ISBLANK(Data_Nascimento__c), NULL, FLOOR((TODAY() - Data_Nascimento__c) / 365.2425))", "Number", 3, 0)
formula(U, "Dias_Internamento__c", "Dias de Internamento",
        "IF(ISBLANK(Data_Admissao__c), NULL, IF(ISBLANK(Data_Alta__c), TODAY(), Data_Alta__c) - Data_Admissao__c)", "Number", 5, 0)
formula(U, "Dias_Ate_Alta_Prevista__c", "Dias até Alta Prevista",
        "IF(OR(ISBLANK(Data_Prevista_Alta__c), NOT(ISBLANK(Data_Alta__c))), NULL, Data_Prevista_Alta__c - TODAY())", "Number", 5, 0)
rollup(U, "Total_Ocorrencias__c", "Total de Ocorrências", "Ocorrencia__c", "Utente__c", "count")
rollup(U, "Total_Quedas__c", "Total de Quedas", "Ocorrencia__c", "Utente__c", "count", filters=[("Tipo__c", "equals", "Queda")])
rollup(U, "Data_Ultima_Avaliacao__c", "Data da Última Avaliação", "Avaliacao__c", "Utente__c", "max", summarized="Data_Avaliacao__c")

vrule(U, "Alta_Prevista_Apos_Admissao", "A data prevista de alta não pode ser anterior à admissão.",
      "AND(NOT(ISBLANK(Data_Prevista_Alta__c)), Data_Prevista_Alta__c < Data_Admissao__c)",
      "A data prevista de alta tem de ser igual ou posterior à data de admissão.", "Data_Prevista_Alta__c")
vrule(U, "Data_Saida_Obrigatoria", "Estados finais (Alta, Óbito, Transferido) exigem data de saída.",
      'AND(OR(ISPICKVAL(Estado__c, "Alta"), ISPICKVAL(Estado__c, "Obito"), ISPICKVAL(Estado__c, "Transferido")), ISBLANK(Data_Alta__c))',
      "Indique a Data de Alta / Saída quando o estado é Alta, Óbito ou Transferido.", "Data_Alta__c")
vrule(U, "Numero_SNS_Formato", "O n.º de utente SNS deve ter exatamente 9 dígitos.",
      'AND(NOT(ISBLANK(Numero_SNS__c)), NOT(REGEX(Numero_SNS__c, "[0-9]{9}")))',
      "O N.º de Utente SNS deve ter exatamente 9 dígitos (sem espaços).", "Numero_SNS__c")

common_u = ["NAME", "Numero_Processo__c", "Estado__c", "Nivel_Dependencia__c", "Quarto_Cama__c", "Data_Admissao__c", "Data_Prevista_Alta__c"]
listview(U, "Internados", "Utentes internados", common_u, [("Estado__c", "equals", "Internado")])
listview(U, "Requer_Atencao", "Utentes que requerem atenção", common_u + ["Motivo_Alerta__c"], [("Requer_Atencao__c", "equals", "1")])
listview(U, "Alta_Proximos_7_Dias", "Alta prevista nos próximos 7 dias", common_u,
         [("Estado__c", "equals", "Internado"), ("Data_Prevista_Alta__c", "equals", "NEXT_N_DAYS:7")])
listview(U, "Todos", "Todos os utentes", common_u)

# ---- Plano_Individual_Intervencao__c (PII)
P = "Plano_Individual_Intervencao__c"
obj(P, "Plano Individual de Intervenção", "Planos Individuais de Intervenção", "N.º do PII", "AutoNumber", "PII-{0000}",
    "ControlledByParent", "Plano Individual de Intervenção (PII) elaborado pela equipa multidisciplinar e revisto periodicamente.")
master_detail(P, "Utente__c", "Utente", U, "Planos Individuais de Intervenção", "Planos_Intervencao")
picklist(P, "Estado__c", "Estado do PII", [("Rascunho", "Rascunho"), ("Em_Vigor", "Em vigor"), ("Em_Revisao", "Em revisão"), ("Encerrado", "Encerrado")],
         required=True, default="Rascunho", track=True)
date(P, "Data_Inicio__c", "Data de Início")
date(P, "Data_Proxima_Revisao__c", "Data da Próxima Revisão", help_text="Por defeito, 90 dias após o início ou a última revisão.")
lookup_user(P, "Responsavel__c", "Responsável (Gestor de Caso)", "PIIs_Responsavel")
longtext(P, "Diagnostico_Necessidades__c", "Diagnóstico de Necessidades", 32768, 5)
longtext(P, "Objetivos__c", "Objetivos", 32768, 5)
longtext(P, "Intervencoes__c", "Intervenções Planeadas", 32768, 5)
formula(P, "Revisao_Em_Atraso__c", "Revisão em Atraso",
        'AND(NOT(ISPICKVAL(Estado__c, "Encerrado")), NOT(ISBLANK(Data_Proxima_Revisao__c)), Data_Proxima_Revisao__c < TODAY())', "Checkbox")
vrule(P, "Revisao_Apos_Inicio", "A próxima revisão não pode ser anterior ao início do plano.",
      "AND(NOT(ISBLANK(Data_Proxima_Revisao__c)), NOT(ISBLANK(Data_Inicio__c)), Data_Proxima_Revisao__c < Data_Inicio__c)",
      "A data da próxima revisão tem de ser posterior à data de início do PII.", "Data_Proxima_Revisao__c")
listview(P, "Em_Vigor", "PII em vigor", ["NAME", "Utente__c", "Estado__c", "Data_Inicio__c", "Data_Proxima_Revisao__c", "Responsavel__c"],
         [("Estado__c", "equals", "Em_Vigor")])

# ---- Avaliacao__c
A = "Avaliacao__c"
obj(A, "Avaliação", "Avaliações", "N.º da Avaliação", "AutoNumber", "AV-{0000}", "ControlledByParent",
    "Avaliações com escalas validadas: Índice de Barthel, Escala de Morse e Escala de Braden.")
master_detail(A, "Utente__c", "Utente", U, "Avaliações", "Avaliacoes")
picklist(A, "Tipo_Avaliacao__c", "Tipo de Avaliação", [("Barthel", "Índice de Barthel (AVD)"), ("Morse", "Escala de Morse (risco de queda)"),
                                                        ("Braden", "Escala de Braden (úlceras por pressão)")], required=True)
date(A, "Data_Avaliacao__c", "Data da Avaliação", required=True)
number(A, "Pontuacao__c", "Pontuação", 3, 0, help_text="Barthel 0–100 | Morse 0–125 | Braden 6–23")
lookup_user(A, "Avaliador__c", "Avaliador(a)", "Avaliacoes_Avaliador")
longtext(A, "Observacoes__c", "Observações", 32768, 3)
formula(A, "Classificacao__c", "Classificação",
        'CASE(TEXT(Tipo_Avaliacao__c),\n'
        ' "Barthel", IF(Pontuacao__c >= 90, "Independente", IF(Pontuacao__c >= 60, "Dependência ligeira", IF(Pontuacao__c >= 40, "Dependência moderada", IF(Pontuacao__c >= 20, "Dependência severa", "Dependência total")))),\n'
        ' "Morse", IF(Pontuacao__c >= 51, "Risco alto", IF(Pontuacao__c >= 25, "Risco baixo", "Sem risco")),\n'
        ' "Braden", IF(Pontuacao__c <= 16, "Risco alto", "Risco baixo"),\n'
        ' "")', "Text")
formula(A, "Risco_Elevado__c", "Risco Elevado",
        'OR(\n AND(ISPICKVAL(Tipo_Avaliacao__c, "Barthel"), Pontuacao__c < 40),\n AND(ISPICKVAL(Tipo_Avaliacao__c, "Morse"), Pontuacao__c >= 51),\n AND(ISPICKVAL(Tipo_Avaliacao__c, "Braden"), Pontuacao__c <= 16)\n)', "Checkbox")
vrule(A, "Pontuacao_Dentro_Da_Escala", "Garante que a pontuação respeita os limites de cada escala.",
      'OR(\n ISBLANK(Pontuacao__c),\n AND(ISPICKVAL(Tipo_Avaliacao__c, "Barthel"), OR(Pontuacao__c < 0, Pontuacao__c > 100)),\n AND(ISPICKVAL(Tipo_Avaliacao__c, "Morse"), OR(Pontuacao__c < 0, Pontuacao__c > 125)),\n AND(ISPICKVAL(Tipo_Avaliacao__c, "Braden"), OR(Pontuacao__c < 6, Pontuacao__c > 23))\n)',
      "Pontuação obrigatória e dentro dos limites: Barthel 0–100, Morse 0–125, Braden 6–23.", "Pontuacao__c")
vrule(A, "Data_Avaliacao_Nao_Futura", "Não é possível registar avaliações com data futura.",
      "Data_Avaliacao__c > TODAY()", "A data da avaliação não pode ser futura.", "Data_Avaliacao__c")
listview(A, "Risco_Elevado", "Avaliações com risco elevado", ["NAME", "Utente__c", "Tipo_Avaliacao__c", "Pontuacao__c", "Classificacao__c", "Data_Avaliacao__c"],
         [("Risco_Elevado__c", "equals", "1")])

# ---- Ocorrencia__c
O = "Ocorrencia__c"
obj(O, "Ocorrência", "Ocorrências", "N.º da Ocorrência", "AutoNumber", "OC-{0000}", "ControlledByParent",
    "Registo de quedas e outros incidentes/eventos adversos.")
master_detail(O, "Utente__c", "Utente", U, "Ocorrências", "Ocorrencias")
picklist(O, "Tipo__c", "Tipo de Ocorrência", [("Queda", "Queda"), ("Ulcera_Pressao", "Úlcera por pressão"), ("Erro_Medicacao", "Erro de medicação"),
                                              ("Agitacao", "Agitação / alteração de comportamento"), ("Outro", "Outro")], required=True)
date(O, "Data_Hora__c", "Data e Hora", required=True, typ="DateTime")
picklist(O, "Gravidade__c", "Gravidade", [("Sem_Dano", "Sem dano"), ("Ligeira", "Dano ligeiro"), ("Moderada", "Dano moderado"), ("Grave", "Dano grave")],
         required=True, default="Sem_Dano")
picklist(O, "Local__c", "Local", [("Quarto", "Quarto"), ("Casa_Banho", "Casa de banho"), ("Corredor", "Corredor"), ("Sala_Comum", "Sala comum"),
                                  ("Refeitorio", "Refeitório"), ("Exterior", "Espaço exterior")])
longtext(O, "Descricao__c", "Descrição", 32768, 4)
longtext(O, "Acoes_Imediatas__c", "Ações Imediatas", 32768, 3)
checkbox(O, "Medico_Informado__c", "Médico/Enfermeiro Informado")
checkbox(O, "Familia_Informada__c", "Família Informada")
vrule(O, "Data_Ocorrencia_Nao_Futura", "Uma ocorrência não pode ter data/hora futura.",
      "Data_Hora__c > NOW()", "A data e hora da ocorrência não podem ser futuras.", "Data_Hora__c")
vrule(O, "Dano_Exige_Informar_Equipa", "Ocorrências com dano moderado ou grave exigem que a equipa clínica seja informada.",
      'AND(OR(ISPICKVAL(Gravidade__c, "Moderada"), ISPICKVAL(Gravidade__c, "Grave")), NOT(Medico_Informado__c))',
      "Ocorrências com dano moderado ou grave exigem que o médico/enfermeiro seja informado.", "Medico_Informado__c")
listview(O, "Quedas_Este_Mes", "Quedas este mês", ["NAME", "Utente__c", "Data_Hora__c", "Gravidade__c", "Local__c"],
         [("Tipo__c", "equals", "Queda"), ("Data_Hora__c", "equals", "THIS_MONTH")])

# ---------------------------------------------------------------- tabs + app
for o_, motif in [(U, "Custom1: Heart"), (P, "Custom18: Form"), (A, "Custom18: Form"), (O, "Custom1: Heart")]:
    w(f"tabs/{o_}.tab-meta.xml", f"""
<CustomTab {NS}>
    <customObject>true</customObject>
    <motif>{motif}</motif>
</CustomTab>""")

w("applications/CuidaMais_UCC.app-meta.xml", f"""
<CustomApplication {NS}>
    <brand>
        <headerColor>#0B6E6E</headerColor>
        <shouldOverrideOrgTheme>false</shouldOverrideOrgTheme>
    </brand>
    <description>Gestão de utentes numa Unidade de Cuidados Continuados (projeto de portefólio).</description>
    <formFactors>Small</formFactors>
    <formFactors>Large</formFactors>
    <isNavAutoTempTabsDisabled>false</isNavAutoTempTabsDisabled>
    <isNavPersonalizationDisabled>false</isNavPersonalizationDisabled>
    <isNavTabPersistenceDisabled>false</isNavTabPersistenceDisabled>
    <label>CuidaMais UCC</label>
    <navType>Standard</navType>
    <tabs>standard-home</tabs>
    <tabs>{U}</tabs>
    <tabs>{P}</tabs>
    <tabs>{A}</tabs>
    <tabs>{O}</tabs>
    <tabs>standard-Task</tabs>
    <tabs>standard-report</tabs>
    <tabs>standard-Dashboard</tabs>
    <uiType>Lightning</uiType>
</CustomApplication>""")

# ---------------------------------------------------------------- permission set
fp, op_ = "", ""
for o_ in [A, O, P, U]:
    op_ += f"""
    <objectPermissions>
        <allowCreate>true</allowCreate>
        <allowDelete>{'true' if o_ != U else 'false'}</allowDelete>
        <allowEdit>true</allowEdit>
        <allowRead>true</allowRead>
        <modifyAllRecords>false</modifyAllRecords>
        <object>{o_}</object>
        <viewAllRecords>true</viewAllRecords>
    </objectPermissions>"""
for o_ in sorted(FIELDS):
    for api, kind in sorted(FIELDS[o_]):
        if kind in ("req", "md"):
            continue  # campos obrigatórios/master-detail não entram em field permissions
        fp += f"""
    <fieldPermissions>
        <editable>{'true' if kind == 'edit' else 'false'}</editable>
        <field>{o_}.{api}</field>
        <readable>true</readable>
    </fieldPermissions>"""
tabs = "".join(f"""
    <tabSettings>
        <tab>{t}</tab>
        <visibility>Visible</visibility>
    </tabSettings>""" for t in sorted([A, O, P, U]))
w("permissionsets/CuidaMais_Equipa_Clinica.permissionset-meta.xml", f"""
<PermissionSet {NS}>
    <applicationVisibilities>
        <application>CuidaMais_UCC</application>
        <visible>true</visible>
    </applicationVisibilities>
    <description>Acesso da equipa clínica (enfermagem/auxiliares) à app CuidaMais UCC.</description>{fp}
    <hasActivationRequired>false</hasActivationRequired>
    <label>CuidaMais - Equipa Clínica</label>{op_}{tabs}
</PermissionSet>""")
print("Metadados de objetos, app e permission set gerados em", os.path.normpath(ROOT))

# ---------------------------------------------------------------- ordenar elementos
# A Metadata API valida a ordem dos elementos (sequência do XSD, alfabética após fullName).
import glob
import xml.etree.ElementTree as ET
ET.register_namespace("", "http://soap.sforce.com/2006/04/metadata")
_NS = "{http://soap.sforce.com/2006/04/metadata}"
for path in glob.glob(os.path.join(ROOT, "objects", "*", "fields", "*.field-meta.xml")):
    tree = ET.parse(path)
    root = tree.getroot()
    kids = list(root)
    for k in kids:
        root.remove(k)
    kids.sort(key=lambda el: (el.tag != _NS + "fullName", el.tag.replace(_NS, "")))
    for k in kids:
        root.append(k)
    ET.indent(tree, space="    ")
    with open(path, "w", encoding="utf-8") as f:
        f.write(HDR + ET.tostring(root, encoding="unicode") + "\n")
