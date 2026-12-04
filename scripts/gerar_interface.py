#!/usr/bin/env python3
"""Gera a interface: page layouts dos 4 objetos, Quick Action do screen flow, Path do Utente
e a página de registo Lightning (FlexiPage) do Utente."""
import os
from xml.sax.saxutils import escape as e
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "force-app", "main", "default")
NS = 'xmlns="http://soap.sforce.com/2006/04/metadata"'


def w(path, body):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, "w", encoding="utf-8").write('<?xml version="1.0" encoding="UTF-8"?>\n' + body.strip() + "\n")


def item(f):
    name, beh = (f, "Edit") if isinstance(f, str) else f
    return f"\n                <layoutItems>\n                    <behavior>{beh}</behavior>\n                    <field>{name}</field>\n                </layoutItems>"


def section(label, left, right=()):
    cols = "".join(f"\n            <layoutColumns>{''.join(item(f) for f in col)}\n            </layoutColumns>" if col else "\n            <layoutColumns/>"
                   for col in (left, right))
    return f"""
    <layoutSections>
        <customLabel>true</customLabel>
        <detailHeading>true</detailHeading>
        <editHeading>true</editHeading>
        <label>{e(label)}</label>{cols}
        <style>TwoColumnsTopToBottom</style>
    </layoutSections>"""


SYS = section("Informação do sistema", [("CreatedById", "Readonly")], [("LastModifiedById", "Readonly")])
R, RO = "Required", "Readonly"


def related(name, fields):
    return "\n    <relatedLists>" + "".join(f"\n        <fields>{f}</fields>" for f in fields) + f"\n        <relatedList>{name}</relatedList>\n    </relatedLists>"


ACTIVITY = related("RelatedActivityList", ["TASK.SUBJECT", "TASK.DUE_DATE", "TASK.STATUS", "TASK.PRIORITY", "CORE.USERS.FULL_NAME"]) + \
    related("RelatedHistoryList", ["TASK.SUBJECT", "TASK.DUE_DATE", "CORE.USERS.FULL_NAME", "TASK.LAST_UPDATE"])


def actions(extra=()):
    items = list(extra) + [("Edit", "StandardButton"), ("Delete", "StandardButton"), ("Clone", "StandardButton")]
    body = "".join(f"""
        <platformActionListItems>
            <actionName>{a}</actionName>
            <actionType>{t}</actionType>
            <sortOrder>{i}</sortOrder>
        </platformActionListItems>""" for i, (a, t) in enumerate(items))
    return f"\n    <platformActionList>\n        <actionListContext>Record</actionListContext>{body}\n    </platformActionList>"


def layout(obj, name, sections, mini, rel="", acts=""):
    w(f"layouts/{obj}-{name}.layout-meta.xml", f"""
<Layout {NS}>{''.join(sections)}{SYS}
    <miniLayout>{''.join(f'<fields>{m}</fields>' for m in mini)}</miniLayout>{acts}{rel}
    <showEmailCheckbox>false</showEmailCheckbox>
    <showHighlightsPanel>false</showHighlightsPanel>
    <showInteractionLogPanel>false</showInteractionLogPanel>
    <showRunAssignmentRulesCheckbox>false</showRunAssignmentRulesCheckbox>
    <showSubmitAndAttachButton>false</showSubmitAndAttachButton>
</Layout>""")


# ---------------- Utente
layout("Utente__c", "Utente Layout", [
    section("Identificação", [("Name", R), "Numero_Processo__c", "Numero_SNS__c", "Data_Nascimento__c", ("Idade__c", RO), "Sexo__c"], ["OwnerId"]),
    section("Internamento", [("Estado__c", R), "Tipologia__c", "Quarto_Cama__c"],
            [("Data_Admissao__c", R), "Data_Prevista_Alta__c", "Data_Alta__c", ("Dias_Internamento__c", RO), ("Dias_Ate_Alta_Prevista__c", RO)]),
    section("Estado clínico e alertas", ["Nivel_Dependencia__c", "Ultimo_Score_Barthel__c", ("Data_Ultima_Avaliacao__c", RO)],
            ["Requer_Atencao__c", "Motivo_Alerta__c", ("Total_Ocorrencias__c", RO), ("Total_Quedas__c", RO)]),
    section("Família", ["Familiar_Referencia__c", "Contacto_Familiar__c"], ["Email_Familiar__c"]),
    section("Proteção de dados (RGPD)", ["Consentimento_RGPD__c"], []),
], ["Estado__c", "Nivel_Dependencia__c", "Quarto_Cama__c"],
    related("Plano_Individual_Intervencao__c.Utente__c", ["NAME", "Estado__c", "Data_Inicio__c", "Data_Proxima_Revisao__c", "Revisao_Em_Atraso__c"]) +
    related("Avaliacao__c.Utente__c", ["NAME", "Tipo_Avaliacao__c", "Data_Avaliacao__c", "Pontuacao__c", "Classificacao__c", "Risco_Elevado__c"]) +
    related("Ocorrencia__c.Utente__c", ["NAME", "Tipo__c", "Data_Hora__c", "Gravidade__c", "Local__c"]) + ACTIVITY,
    actions([("Utente__c.Registar_Ocorrencia", "QuickAction")]))

# ---------------- PII
layout("Plano_Individual_Intervencao__c", "Plano Individual de Intervenção Layout", [
    section("Plano", [("Name", RO), ("Utente__c", R), ("Estado__c", R), "Responsavel__c"],
            ["Data_Inicio__c", "Data_Proxima_Revisao__c", ("Revisao_Em_Atraso__c", RO)]),
    section("Conteúdo do PII", ["Diagnostico_Necessidades__c", "Objetivos__c", "Intervencoes__c"], []),
], ["Estado__c", "Data_Proxima_Revisao__c"], ACTIVITY, actions())

# ---------------- Avaliação
layout("Avaliacao__c", "Avaliação Layout", [
    section("Avaliação", [("Name", RO), ("Utente__c", R), ("Tipo_Avaliacao__c", R), ("Data_Avaliacao__c", R), "Avaliador__c"],
            ["Pontuacao__c", ("Classificacao__c", RO), ("Risco_Elevado__c", RO)]),
    section("Observações", ["Observacoes__c"], []),
], ["Tipo_Avaliacao__c", "Pontuacao__c", "Classificacao__c"], ACTIVITY, actions())

# ---------------- Ocorrência
layout("Ocorrencia__c", "Ocorrência Layout", [
    section("Ocorrência", [("Name", RO), ("Utente__c", R), ("Tipo__c", R), ("Data_Hora__c", R)],
            [("Gravidade__c", R), "Local__c", "Medico_Informado__c", "Familia_Informada__c"]),
    section("Descrição", ["Descricao__c", "Acoes_Imediatas__c"], []),
], ["Tipo__c", "Gravidade__c", "Data_Hora__c"], ACTIVITY, actions())

# ---------------- Quick Action (screen flow) no Utente
w("quickActions/Utente__c.Registar_Ocorrencia.quickAction-meta.xml", f"""
<QuickAction {NS}>
    <description>Abre o fluxo de ecrã UCC 04 para registar uma queda ou outra ocorrência.</description>
    <flowDefinition>Registo_Rapido_Ocorrencia</flowDefinition>
    <label>Registar Ocorrência</label>
    <optionsCreateFeedItem>false</optionsCreateFeedItem>
    <type>Flow</type>
</QuickAction>""")

# ---------------- Path (Caminho) sobre o Estado do Utente
steps = [("Em_Avaliacao", ["Data_Admissao__c", "Quarto_Cama__c", "Familiar_Referencia__c"],
          "Confirmar dados de admissão. Fazer as avaliações iniciais (Barthel, Morse, Braden) nas primeiras 48h."),
         ("Internado", ["Nivel_Dependencia__c", "Data_Prevista_Alta__c", "Requer_Atencao__c"],
          "Garantir que o PII está Em vigor e que as tarefas de avaliação foram concluídas."),
         ("Alta", ["Data_Alta__c"], "Registar a data de alta. Confirmar ensinos ao cuidador e nota de alta."),
         ("Obito", ["Data_Alta__c"], "Registar a data do óbito e encerrar o PII."),
         ("Transferido", ["Data_Alta__c"], "Registar a data de saída e o destino nas observações do PII.")]
st = "".join(f"""
    <pathAssistantSteps>{''.join(f'<fieldNames>{f}</fieldNames>' for f in fs)}
        <info>{e('<p>' + info + '</p>')}</info>
        <picklistValueName>{v}</picklistValueName>
    </pathAssistantSteps>""" for v, fs, info in steps)
w("pathAssistants/Percurso_do_Utente.pathAssistant-meta.xml", f"""
<PathAssistant {NS}>
    <active>true</active>
    <entityName>Utente__c</entityName>
    <fieldName>Estado__c</fieldName>
    <masterLabel>Percurso do Utente</masterLabel>{st}
    <recordTypeName>__MASTER__</recordTypeName>
</PathAssistant>""")


# ---------------- FlexiPage do Utente
def comp(name, ident, props=(), vis=None):
    p = "".join(f"<componentInstanceProperties><name>{k}</name><value>{e(v)}</value></componentInstanceProperties>" for k, v in props)
    v = ""
    if vis:
        v = (f"<visibilityRule><criteria><leftValue>{vis[0]}</leftValue><operator>EQUAL</operator>"
             f"<rightValue>{vis[1]}</rightValue></criteria></visibilityRule>")
    return f"<itemInstances><componentInstance>{p}<componentName>{name}</componentName><identifier>{ident}</identifier>{v}</componentInstance></itemInstances>"


def region(name, comps):
    return f"<flexiPageRegions>{''.join(comps)}<name>{name}</name><type>Region</type></flexiPageRegions>"


alerta = ('<p style="text-align: left;"><b style="color: rgb(194, 57, 52); font-size: 16px;">⚠ Este utente requer atenção</b></p>'
          '<p>Consulte o campo <b>Motivo do Alerta</b> na secção Estado clínico e as tarefas abertas.</p>')
body = (region("header", [comp("force:highlightsPanel", "highlights", [("collapsed", "false"), ("numVisibleActions", "4")]),
                          comp("runtime_sales_pathassistant:pathAssistant", "path", [("hideUpdateButton", "false")])]) +
        region("main", [comp("flexipage:richText", "alertaRequerAtencao", [("decorate", "true"), ("richTextValue", alerta)],
                             ("{!Record.Requer_Atencao__c}", "true")),
                        comp("force:detailPanel", "detalhes")]) +
        region("sidebar", [comp("force:relatedListContainer", "relacionados"),
                           comp("runtime_sales_activities:activityPanel", "atividade")]))
import xml.dom.minidom as md
doc = (f'<FlexiPage {NS}>{body}<masterLabel>Utente - Página de Registo</masterLabel>'
       f'<sobjectType>Utente__c</sobjectType><template><name>flexipage:recordHomeTemplateDesktop</name></template><type>RecordPage</type></FlexiPage>')
pretty = md.parseString(doc.encode()).toprettyxml(indent="    ").split("\n", 1)[1]
w("flexipages/Utente_Pagina_Registo.flexipage-meta.xml", "\n".join(l for l in pretty.splitlines() if l.strip()))
print("Interface gerada")
