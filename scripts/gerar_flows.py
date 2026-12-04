#!/usr/bin/env python3
"""Gera os 5 fluxos (Flow) do projeto CuidaMais UCC em formato source.
Os fluxos são gerados com <status>Draft</status>: depois do deploy, abra cada um no
Flow Builder, reveja e clique em Ativar (boa prática em orgs de produção / Developer Edition)."""
import os
from xml.sax.saxutils import escape as e

API = "62.0"
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "force-app", "main", "default", "flows")
os.makedirs(ROOT, exist_ok=True)


def val(v):
    """Converte um valor Python numa tag <value> de Flow."""
    if isinstance(v, bool):
        return f"<booleanValue>{str(v).lower()}</booleanValue>"
    if isinstance(v, (int, float)):
        return f"<numberValue>{v}</numberValue>"
    if isinstance(v, str) and v.startswith("@"):
        return f"<elementReference>{v[1:]}</elementReference>"
    return f"<stringValue>{e(v)}</stringValue>"


def conn(target, tag="connector"):
    return f"<{tag}><targetReference>{target}</targetReference></{tag}>" if target else ""


def head(name, label):
    return f"<name>{name}</name><label>{e(label)}</label><locationX>0</locationX><locationY>0</locationY>"


def assigns(d):
    return "".join(f"<inputAssignments><field>{k}</field><value>{val(v)}</value></inputAssignments>" for k, v in d.items())


def create(name, label, obj, fields, nxt=None, fault=None):
    return (f"<recordCreates>{head(name, label)}{conn(nxt)}{conn(fault, 'faultConnector')}"
            f"{assigns(fields)}<object>{obj}</object><storeOutputAutomatically>true</storeOutputAutomatically></recordCreates>")


def update(name, label, obj, id_ref, fields, nxt=None, fault=None):
    return (f"<recordUpdates>{head(name, label)}{conn(nxt)}{conn(fault, 'faultConnector')}<filterLogic>and</filterLogic>"
            f"<filters><field>Id</field><operator>EqualTo</operator><value>{val(id_ref)}</value></filters>"
            f"{assigns(fields)}<object>{obj}</object></recordUpdates>")


def decision(name, label, rules, default=None, default_label="Não"):
    r = ""
    for rname, rlabel, conds, target in rules:
        c = "".join(f"<conditions><leftValueReference>{l}</leftValueReference><operator>{op}</operator>"
                    f"<rightValue>{val(v)}</rightValue></conditions>" for l, op, v in conds)
        r += f"<rules><name>{rname}</name><conditionLogic>and</conditionLogic>{c}{conn(target)}<label>{e(rlabel)}</label></rules>"
    return f"<decisions>{head(name, label)}{conn(default, 'defaultConnector')}<defaultConnectorLabel>{e(default_label)}</defaultConnectorLabel>{r}</decisions>"


def formula(name, dtype, expr):
    return f"<formulas><name>{name}</name><dataType>{dtype}</dataType><expression>{e(expr)}</expression></formulas>"


def template(name, txt):
    return f"<textTemplates><name>{name}</name><isViewedAsPlainText>true</isViewedAsPlainText><text>{e(txt)}</text></textTemplates>"


def var(name, dtype="String", is_input=False, default=None):
    d = f"<value>{val(default)}</value>" if default is not None else ""
    return (f"<variables><name>{name}</name><dataType>{dtype}</dataType><isCollection>false</isCollection>"
            f"<isInput>{str(is_input).lower()}</isInput><isOutput>false</isOutput>{d}</variables>")


def task(name, label, subject, what, owner, due, desc_ref=None, nxt=None, priority="High"):
    f = {"Subject": subject, "WhatId": what, "OwnerId": owner, "ActivityDate": due, "Priority": priority, "Status": "Not Started"}
    if desc_ref:
        f["Description"] = desc_ref
    return create(name, label, "Task", f, nxt)


PMV = ("<processMetadataValues><name>BuilderType</name><value><stringValue>LightningFlowBuilder</stringValue></value></processMetadataValues>"
       "<processMetadataValues><name>CanvasMode</name><value><stringValue>AUTO_LAYOUT_CANVAS</stringValue></value></processMetadataValues>"
       "<processMetadataValues><name>OriginBuilderType</name><value><stringValue>LightningFlowBuilder</stringValue></value></processMetadataValues>")


def flow(api_name, label, desc, process_type, start, parts):
    """parts: dict tag->lista de strings. As secções são escritas na ordem do XSD (alfabética)."""
    order = ["actionCalls", "apiVersion", "decisions", "description", "dynamicChoiceSets", "environments", "formulas",
             "interviewLabel", "label", "processMetadataValues", "processType", "recordCreates", "recordUpdates",
             "screens", "start", "status", "textTemplates", "variables"]
    fixed = {
        "apiVersion": [f"<apiVersion>{API}</apiVersion>"],
        "description": [f"<description>{e(desc)}</description>"],
        "environments": ["<environments>Default</environments>"],
        "interviewLabel": [f"<interviewLabel>{e(label)} {{!$Flow.CurrentDateTime}}</interviewLabel>"],
        "label": [f"<label>{e(label)}</label>"],
        "processMetadataValues": [PMV],
        "processType": [f"<processType>{process_type}</processType>"],
        "start": [start],
        "status": ["<status>Active</status>"],
    }
    body = ""
    for tag in order:
        for chunk in fixed.get(tag, []) + parts.get(tag, []):
            body += chunk
    doc = (f'<?xml version="1.0" encoding="UTF-8"?>\n<Flow xmlns="http://soap.sforce.com/2006/04/metadata" '
           f'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">{body}</Flow>')
    # indentação legível
    from xml.dom import minidom
    pretty = minidom.parseString(doc.encode("utf-8")).toprettyxml(indent="    ", encoding="UTF-8").decode("utf-8")
    pretty = "\n".join(l for l in pretty.splitlines() if l.strip())
    with open(os.path.join(ROOT, f"{api_name}.flow-meta.xml"), "w", encoding="utf-8") as fh:
        fh.write(pretty + "\n")


def rt_start(obj, first, trigger="Create", not_null=None, extra=None, logic="and"):
    """extra: lista de (campo, operador, valor) adicionais às condições de entrada."""
    conds = []
    if not_null:
        conds.append((not_null, "IsNull", False))
    conds += extra or []
    filt = ""
    if conds:
        filt = f"<filterLogic>{logic}</filterLogic>" + "".join(
            f"<filters><field>{f_}</field><operator>{op}</operator><value>{val(v)}</value></filters>" for f_, op, v in conds)
    return (f"<start><locationX>0</locationX><locationY>0</locationY>{conn(first)}{filt}<object>{obj}</object>"
            f"<recordTriggerType>{trigger}</recordTriggerType><triggerType>RecordAfterSave</triggerType></start>")


def sched_start(obj, first, field_, value, time="07:00:00.000Z"):
    return (f"<start><locationX>0</locationX><locationY>0</locationY>{conn(first)}<filterLogic>and</filterLogic>"
            f"<filters><field>{field_}</field><operator>EqualTo</operator><value>{val(value)}</value></filters>"
            f"<object>{obj}</object><schedule><frequency>Daily</frequency><startDate>2026-12-01</startDate>"
            f"<startTime>{time}</startTime></schedule><triggerType>Scheduled</triggerType></start>")


# ===================================================================== 1. Admissão
flow("Utente_Admissao_Criar_PII_Tarefas", "UCC 01 - Admissão: criar PII e tarefas de avaliação inicial",
     "Quando um utente é criado (admissão) com estado Em avaliação ou Internado, cria um PII em rascunho com revisão a 90 dias e três tarefas de avaliação inicial (Barthel, Morse, Braden) com prazo de 48 horas.",
     "AutoLaunchedFlow", rt_start("Utente__c", "Criar_PII_Rascunho", not_null="Data_Admissao__c",
              extra=[("Estado__c", "EqualTo", "Em_Avaliacao"), ("Estado__c", "EqualTo", "Internado")], logic="1 AND (2 OR 3)"), {
         "formulas": [formula("fxPrazo48h", "Date", "{!$Record.Data_Admissao__c} + 2"),
                      formula("fxRevisao90Dias", "Date", "{!$Record.Data_Admissao__c} + 90")],
         "textTemplates": [template("ttDescricaoAvaliacao",
                                    "Avaliação inicial obrigatória nas primeiras 48h após a admissão de {!$Record.Name} (Processo {!$Record.Numero_Processo__c}). Registar o resultado no separador Avaliações do utente.")],
         "recordCreates": [
             create("Criar_PII_Rascunho", "Criar PII em rascunho", "Plano_Individual_Intervencao__c",
                    {"Utente__c": "@$Record.Id", "Estado__c": "Rascunho", "Data_Inicio__c": "@$Record.Data_Admissao__c",
                     "Data_Proxima_Revisao__c": "@fxRevisao90Dias"}, "Tarefa_Barthel"),
             task("Tarefa_Barthel", "Tarefa: avaliação Barthel", "Avaliação inicial: Índice de Barthel (48h)", "@$Record.Id",
                  "@$Record.OwnerId", "@fxPrazo48h", "@ttDescricaoAvaliacao", "Tarefa_Morse"),
             task("Tarefa_Morse", "Tarefa: avaliação Morse", "Avaliação inicial: Escala de Morse - risco de queda (48h)", "@$Record.Id",
                  "@$Record.OwnerId", "@fxPrazo48h", "@ttDescricaoAvaliacao", "Tarefa_Braden"),
             task("Tarefa_Braden", "Tarefa: avaliação Braden", "Avaliação inicial: Escala de Braden - úlceras por pressão (48h)", "@$Record.Id",
                  "@$Record.OwnerId", "@fxPrazo48h", "@ttDescricaoAvaliacao"),
         ]})

# ===================================================================== 2. Avaliação de risco
flow("Avaliacao_Alerta_Risco", "UCC 02 - Avaliação: atualizar dependência e alertar risco elevado",
     "Após registar uma avaliação: (a) se for Barthel, atualiza o nível de dependência e o último score do utente; (b) se o risco for elevado, sinaliza o utente, cria tarefa para a enfermagem e envia email de alerta.",
     "AutoLaunchedFlow", rt_start("Avaliacao__c", "Decisao_E_Barthel", not_null="Pontuacao__c"), {
         "formulas": [
             formula("fxNivelDependencia", "String",
                     'IF({!$Record.Pontuacao__c} >= 90, "Independente", IF({!$Record.Pontuacao__c} >= 60, "Ligeira", '
                     'IF({!$Record.Pontuacao__c} >= 40, "Moderada", IF({!$Record.Pontuacao__c} >= 20, "Severa", "Total"))))'),
             formula("fxMotivo", "String",
                     '"Avaliação " & TEXT({!$Record.Tipo_Avaliacao__c}) & " de " & TEXT({!$Record.Data_Avaliacao__c}) & ": " & '
                     'TEXT({!$Record.Pontuacao__c}) & " pontos (" & {!$Record.Classificacao__c} & ")"'),
             formula("fxAmanha", "Date", "{!$Flow.CurrentDate} + 1"),
         ],
         "variables": [var("varEmailEnfermagem", "String", default="alertas@example.com")],
         "textTemplates": [
             template("ttAssuntoEmail", "[CuidaMais UCC] Risco elevado - {!$Record.Utente__r.Name}"),
             template("ttCorpoEmail",
                      "Olá equipa de enfermagem,\n\nFoi registada uma avaliação com risco elevado:\n"
                      "Utente: {!$Record.Utente__r.Name} (Processo {!$Record.Utente__r.Numero_Processo__c})\n"
                      "Quarto/Cama: {!$Record.Utente__r.Quarto_Cama__c}\n"
                      "Escala: {!$Record.Tipo_Avaliacao__c}\nPontuação: {!$Record.Pontuacao__c} ({!$Record.Classificacao__c})\n\n"
                      "Foi criada uma tarefa para rever o plano de cuidados nas próximas 24h.\n\n"
                      "Mensagem automática - CuidaMais UCC (dados fictícios de demonstração)."),
         ],
         "decisions": [
             decision("Decisao_E_Barthel", "É uma avaliação de Barthel?",
                      [("Sim_Barthel", "Sim, Barthel", [("$Record.Tipo_Avaliacao__c", "EqualTo", "Barthel")], "Atualizar_Nivel_Dependencia")],
                      "Decisao_Risco_Elevado", "Outra escala"),
             decision("Decisao_Risco_Elevado", "Risco elevado?",
                      [("Sim_Risco_Elevado", "Sim, risco elevado", [("$Record.Risco_Elevado__c", "EqualTo", True)], "Sinalizar_Utente")],
                      None, "Sem risco elevado"),
         ],
         "recordUpdates": [
             update("Atualizar_Nivel_Dependencia", "Atualizar nível de dependência do utente", "Utente__c", "@$Record.Utente__c",
                    {"Nivel_Dependencia__c": "@fxNivelDependencia", "Ultimo_Score_Barthel__c": "@$Record.Pontuacao__c"},
                    "Decisao_Risco_Elevado"),
             update("Sinalizar_Utente", "Sinalizar utente (Requer Atenção)", "Utente__c", "@$Record.Utente__c",
                    {"Requer_Atencao__c": True, "Motivo_Alerta__c": "@fxMotivo"}, "Tarefa_Enfermagem"),
         ],
         "recordCreates": [
             task("Tarefa_Enfermagem", "Tarefa para enfermagem", "Rever plano de cuidados - avaliação com risco elevado",
                  "@$Record.Utente__c", "@$Record.Utente__r.OwnerId", "@fxAmanha", "@fxMotivo", "Enviar_Email_Alerta"),
         ],
         "actionCalls": [
             "<actionCalls>" + head("Enviar_Email_Alerta", "Enviar email de alerta à enfermagem") +
             "<actionName>emailSimple</actionName><actionType>emailSimple</actionType>"
             "<flowTransactionModel>CurrentTransaction</flowTransactionModel>"
             "<inputParameters><name>emailAddresses</name><value><elementReference>varEmailEnfermagem</elementReference></value></inputParameters>"
             "<inputParameters><name>emailSubject</name><value><elementReference>ttAssuntoEmail</elementReference></value></inputParameters>"
             "<inputParameters><name>emailBody</name><value><elementReference>ttCorpoEmail</elementReference></value></inputParameters>"
             "</actionCalls>"
         ]})

# ===================================================================== 3a. Revisão do PII (agendado)
flow("PII_Lembrete_Revisao_90_Dias", "UCC 03a - Agendado: lembrete de revisão do PII",
     "Corre diariamente sobre os PII em vigor: 7 dias antes da data de revisão cria uma tarefa para o gestor de caso; no próprio dia muda o estado do PII para Em revisão.",
     "AutoLaunchedFlow", sched_start("Plano_Individual_Intervencao__c", "Decisao_Data_Revisao", "Estado__c", "Em_Vigor"), {
         "formulas": [formula("fxDaqui7Dias", "Date", "{!$Flow.CurrentDate} + 7"),
                      formula("fxResponsavel", "String",
                              "IF(ISBLANK({!$Record.Responsavel__c}), {!$Record.Utente__r.OwnerId}, {!$Record.Responsavel__c})")],
         "decisions": [decision("Decisao_Data_Revisao", "Quando é a revisão?", [
             ("Revisao_Em_7_Dias", "Revisão daqui a 7 dias", [("$Record.Data_Proxima_Revisao__c", "EqualTo", "@fxDaqui7Dias")], "Tarefa_Preparar_Revisao"),
             ("Revisao_Hoje", "Revisão hoje", [("$Record.Data_Proxima_Revisao__c", "EqualTo", "@$Flow.CurrentDate")], "Marcar_Em_Revisao"),
         ], None, "Nada a fazer")],
         "recordCreates": [task("Tarefa_Preparar_Revisao", "Tarefa: preparar revisão do PII",
                                "Preparar revisão do PII (reunião da equipa multidisciplinar)", "@$Record.Id", "@fxResponsavel",
                                "@$Record.Data_Proxima_Revisao__c", None, None, "Normal")],
         "recordUpdates": [update("Marcar_Em_Revisao", "Marcar PII como Em revisão", "Plano_Individual_Intervencao__c", "@$Record.Id",
                                  {"Estado__c": "Em_Revisao"})],
     })

# ===================================================================== 3b. Alta próxima (agendado)
flow("Utente_Alerta_Alta_Proxima", "UCC 03b - Agendado: alerta de data prevista de alta",
     "Corre diariamente sobre os utentes internados e, 7 dias antes da data prevista de alta, cria uma tarefa de preparação da alta (família, ensinos, articulação com a ECL).",
     "AutoLaunchedFlow", sched_start("Utente__c", "Decisao_Alta_Em_7_Dias", "Estado__c", "Internado", "07:15:00.000Z"), {
         "formulas": [formula("fxDaqui7Dias", "Date", "{!$Flow.CurrentDate} + 7")],
         "textTemplates": [template("ttDescricaoAlta",
                                    "Alta prevista para {!$Record.Data_Prevista_Alta__c}. Checklist: contactar familiar de referência ({!$Record.Familiar_Referencia__c}, {!$Record.Contacto_Familiar__c}); ensinos ao cuidador; nota de alta de enfermagem; articulação com a Equipa de Cuidados Continuados (ECL) / centro de saúde.")],
         "decisions": [decision("Decisao_Alta_Em_7_Dias", "Alta prevista daqui a 7 dias?", [
             ("Sim_Alta_7_Dias", "Sim", [("$Record.Data_Prevista_Alta__c", "EqualTo", "@fxDaqui7Dias")], "Tarefa_Preparar_Alta")],
             None, "Não")],
         "recordCreates": [task("Tarefa_Preparar_Alta", "Tarefa: preparar alta", "Preparar alta do utente (7 dias)", "@$Record.Id",
                                "@$Record.OwnerId", "@$Record.Data_Prevista_Alta__c", "@ttDescricaoAlta")],
     })

# ===================================================================== 4. Screen flow ocorrência
def sfield(name, label, ftype, dtype=None, required=False, choices=None, default=None):
    s = f"<fields><name>{name}</name>"
    if choices:
        s += f"<choiceReferences>{choices}</choiceReferences>"
    if dtype:
        s += f"<dataType>{dtype}</dataType>"
    if default is not None:
        s += f"<defaultValue>{val(default)}</defaultValue>"
    s += f"<fieldText>{e(label)}</fieldText><fieldType>{ftype}</fieldType>"
    if ftype != "DisplayText":
        s += f"<isRequired>{str(required).lower()}</isRequired>"
    return s + "</fields>"


def screen(name, label, fields, nxt=None, allow_back=False):
    return (f"<screens>{head(name, label)}<allowBack>{str(allow_back).lower()}</allowBack><allowFinish>true</allowFinish>"
            f"<allowPause>false</allowPause>{conn(nxt)}{''.join(fields)}<showFooter>true</showFooter><showHeader>true</showHeader></screens>")


def pcs(name, field_):
    return (f"<dynamicChoiceSets><name>{name}</name><dataType>Picklist</dataType><displayField xsi:nil=\"true\"/>"
            f"<object xsi:nil=\"true\"/><picklistField>{field_}</picklistField><picklistObject>Ocorrencia__c</picklistObject></dynamicChoiceSets>")

flow("Registo_Rapido_Ocorrencia", "UCC 04 - Registo rápido de ocorrência (queda)",
     "Fluxo de ecrã lançado a partir da página do utente (Quick Action) para registar uma queda ou outra ocorrência em menos de 1 minuto. A sinalização do utente em caso de queda é feita pelo fluxo UCC 05.",
     "Flow", "<start><locationX>0</locationX><locationY>0</locationY><connector><targetReference>Ecra_Registo</targetReference></connector></start>", {
         "variables": [var("recordId", "String", is_input=True)],
         "dynamicChoiceSets": [pcs("pcsTipo", "Tipo__c"), pcs("pcsGravidade", "Gravidade__c"), pcs("pcsLocal", "Local__c")],
         "screens": [
             screen("Ecra_Registo", "Registar ocorrência", [
                 sfield("inTipo", "Tipo de ocorrência", "DropdownBox", "String", True, "pcsTipo"),
                 sfield("inDataHora", "Data e hora", "InputField", "DateTime", True, default="@$Flow.CurrentDateTime"),
                 sfield("inGravidade", "Gravidade", "DropdownBox", "String", True, "pcsGravidade"),
                 sfield("inLocal", "Local", "DropdownBox", "String", False, "pcsLocal"),
                 sfield("inDescricao", "Descrição do que aconteceu", "LargeTextArea", None, True),
                 sfield("inAcoes", "Ações imediatas realizadas", "LargeTextArea", None, False),
                 sfield("inMedicoInformado", "Médico/enfermeiro informado", "InputField", "Boolean", True, default=False),
                 sfield("inFamiliaInformada", "Família informada", "InputField", "Boolean", True, default=False),
             ], "Criar_Ocorrencia"),
             screen("Ecra_Confirmacao", "Ocorrência registada", [
                 sfield("dtSucesso", "<p><b>Ocorrência registada com sucesso.</b></p><p>Se foi uma queda, o utente ficou assinalado como <i>Requer Atenção</i>. Lembre-se de reavaliar o risco de queda (Escala de Morse).</p>", "DisplayText")]),
             screen("Ecra_Erro", "Não foi possível registar", [
                 sfield("dtErro", "<p><b>Não foi possível guardar a ocorrência.</b></p><p>{!$Flow.FaultMessage}</p>", "DisplayText")],
                 None, True),
         ],
         "recordCreates": [create("Criar_Ocorrencia", "Criar ocorrência", "Ocorrencia__c", {
             "Utente__c": "@recordId", "Tipo__c": "@inTipo", "Data_Hora__c": "@inDataHora", "Gravidade__c": "@inGravidade",
             "Local__c": "@inLocal", "Descricao__c": "@inDescricao", "Acoes_Imediatas__c": "@inAcoes",
             "Medico_Informado__c": "@inMedicoInformado", "Familia_Informada__c": "@inFamiliaInformada"},
             "Ecra_Confirmacao", "Ecra_Erro")],
     })
# ===================================================================== 5. Queda -> sinalizar (record-triggered)
flow("Ocorrencia_Queda_Sinalizar_Utente", "UCC 05 - Queda: sinalizar utente e pedir reavaliação de Morse",
     "Quando é criada uma ocorrência do tipo Queda (por qualquer via: ecrã, importação, API), sinaliza o utente e cria tarefa para reavaliar o risco de queda em 24h.",
     "AutoLaunchedFlow", rt_start("Ocorrencia__c", "Sinalizar_Utente_Queda", extra=[("Tipo__c", "EqualTo", "Queda")]), {
         "formulas": [formula("fxMotivoQueda", "String",
                              '"Queda registada em " & TEXT(DATEVALUE({!$Record.Data_Hora__c})) & " (" & TEXT({!$Record.Gravidade__c}) & ")"'),
                      formula("fxAmanha", "Date", "{!$Flow.CurrentDate} + 1")],
         "recordUpdates": [update("Sinalizar_Utente_Queda", "Sinalizar utente (Requer Atenção)", "Utente__c", "@$Record.Utente__c",
                                  {"Requer_Atencao__c": True, "Motivo_Alerta__c": "@fxMotivoQueda"}, "Tarefa_Reavaliar_Morse")],
         "recordCreates": [task("Tarefa_Reavaliar_Morse", "Tarefa: reavaliar Morse", "Reavaliar risco de queda (Escala de Morse) após queda",
                                "@$Record.Utente__c", "@$Record.Utente__r.OwnerId", "@fxAmanha", "@fxMotivoQueda")],
     })
print("Fluxos gerados em", os.path.normpath(ROOT))
