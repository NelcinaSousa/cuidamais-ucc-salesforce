#!/usr/bin/env python3
"""Gera a pasta, os relatórios e o dashboard 'CuidaMais — Visão da Direção'."""
import os
from xml.sax.saxutils import escape as e
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "force-app", "main", "default")
NS = 'xmlns="http://soap.sforce.com/2006/04/metadata"'
def w(path, body):
    full = os.path.join(ROOT, path); os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, "w", encoding="utf-8").write('<?xml version="1.0" encoding="UTF-8"?>\n' + body.strip() + "\n")

w("reports/CuidaMais.reportFolder-meta.xml", f"<ReportFolder {NS}>\n    <name>CuidaMais</name>\n</ReportFolder>")
w("dashboards/CuidaMais_Dashboards.dashboardFolder-meta.xml", f"<DashboardFolder {NS}>\n    <name>CuidaMais Dashboards</name>\n</DashboardFolder>")

UT = "CustomEntity$Utente__c"
UT_OC = "CustomEntityCustomEntity$Utente__c$Ocorrencia__c"
UT_AV = "CustomEntityCustomEntity$Utente__c$Avaliacao__c"

def report(api, name, rtype, columns, groups, filters=(), chart=None, date_col="CUST_CREATED_DATE", desc=""):
    cols = "".join(f"\n    <columns>\n        <field>{c}</field>\n    </columns>" for c in columns)
    flt = ""
    if filters:
        flt = "\n    <filter>" + "".join(f"""
        <criteriaItems>
            <column>{c}</column>
            <isUnlocked>true</isUnlocked>
            <operator>{op}</operator>
            <value>{e(v)}</value>
        </criteriaItems>""" for c, op, v in filters) + "\n    </filter>"
    grp = "".join(f"""
    <groupingsDown>
        <dateGranularity>{gran}</dateGranularity>
        <field>{g}</field>
        <sortOrder>Asc</sortOrder>
    </groupingsDown>""" for g, gran in groups)
    ch = ""
    if chart:
        ch = f"""
    <chart>
        <backgroundColor1>#FFFFFF</backgroundColor1>
        <backgroundColor2>#FFFFFF</backgroundColor2>
        <backgroundFadeDir>Diagonal</backgroundFadeDir>
        <chartSummaries>
            <axisBinding>y</axisBinding>
            <column>RowCount</column>
        </chartSummaries>
        <chartType>{chart}</chartType>
        <enableHoverLabels>true</enableHoverLabels>
        <expandOthers>true</expandOthers>
        <groupingColumn>{groups[0][0]}</groupingColumn>
{'        <legendPosition>Right</legendPosition>' + chr(10) if chart == 'Donut' else ''}        <location>CHART_TOP</location>
        <showAxisLabels>true</showAxisLabels>
        <showPercentage>false</showPercentage>
        <showTotal>false</showTotal>
        <showValues>true</showValues>
        <size>Medium</size>
        <summaryAxisRange>Auto</summaryAxisRange>
        <textColor>#000000</textColor>
        <textSize>12</textSize>
        <titleColor>#000000</titleColor>
        <titleSize>18</titleSize>
    </chart>"""
    w(f"reports/CuidaMais/{api}.report-meta.xml", f"""
<Report {NS}>{ch}{cols}
    <description>{e(desc)}</description>{flt}
    <format>Summary</format>{grp}
    <name>{e(name)}</name>
    <params>
        <name>co</name>
        <value>1</value>
    </params>
    <reportType>{rtype}</reportType>
    <scope>organization</scope>
    <showDetails>true</showDetails>
    <showGrandTotal>true</showGrandTotal>
    <showSubTotals>true</showSubTotals>
    <timeFrameFilter>
        <dateColumn>{date_col}</dateColumn>
        <interval>INTERVAL_CUSTOM</interval>
    </timeFrameFilter>
</Report>""")

report("Ocupacao_Atual", "Ocupação atual", UT, ["CUST_NAME", "Utente__c.Quarto_Cama__c", "Utente__c.Data_Admissao__c", "Utente__c.Dias_Internamento__c"],
       [("Utente__c.Tipologia__c", "Day")], [("Utente__c.Estado__c", "equals", "Internado")], "VerticalColumn",
       desc="Utentes internados (capacidade de demonstração: 10 camas).")
report("Utentes_Por_Dependencia", "Utentes por nível de dependência", UT, ["CUST_NAME", "Utente__c.Ultimo_Score_Barthel__c", "Utente__c.Quarto_Cama__c"],
       [("Utente__c.Nivel_Dependencia__c", "Day")], [("Utente__c.Estado__c", "equals", "Internado")], "Donut")
report("Ocorrencias_Por_Mes", "Ocorrências por mês", UT_OC, ["CHILD_NAME", "CUST_NAME", "Ocorrencia__c.Tipo__c", "Ocorrencia__c.Gravidade__c"],
       [("Ocorrencia__c.Data_Hora__c", "Month")], [], "VerticalColumn")
report("Quedas_Por_Local", "Quedas por local", UT_OC, ["CHILD_NAME", "CUST_NAME", "Ocorrencia__c.Data_Hora__c", "Ocorrencia__c.Gravidade__c"],
       [("Ocorrencia__c.Local__c", "Day")], [("Ocorrencia__c.Tipo__c", "equals", "Queda")], "HorizontalBar")
report("Avaliacoes_Risco_Elevado", "Avaliações com risco elevado", UT_AV, ["CHILD_NAME", "CUST_NAME", "Avaliacao__c.Pontuacao__c", "Avaliacao__c.Classificacao__c", "Avaliacao__c.Data_Avaliacao__c"],
       [("Avaliacao__c.Tipo_Avaliacao__c", "Day")], [("Avaliacao__c.Risco_Elevado__c", "equals", "1")], None)
report("Utentes_Requerem_Atencao", "Utentes que requerem atenção", UT, ["CUST_NAME", "Utente__c.Quarto_Cama__c", "Utente__c.Motivo_Alerta__c"],
       [("Utente__c.Nivel_Dependencia__c", "Day")], [("Utente__c.Requer_Atencao__c", "equals", "1"), ("Utente__c.Estado__c", "equals", "Internado")], None)

def comp(report, title, ctype, header):
    chart = ""
    if ctype in ("Donut", "Column", "BarStacked", "Bar"):
        chart = """
            <autoselectColumnsFromReport>true</autoselectColumnsFromReport>
            <chartAxisRange>Auto</chartAxisRange>"""
    ctype_xml = ctype
    extra = ""
    if ctype == "Table":
        extra = "\n            <autoselectColumnsFromReport>true</autoselectColumnsFromReport>\n            <indicatorHighColor>#54C254</indicatorHighColor>\n            <indicatorLowColor>#C25454</indicatorLowColor>\n            <indicatorMiddleColor>#C2C254</indicatorMiddleColor>"
    if ctype == "Metric":
        extra = "\n            <indicatorHighColor>#54C254</indicatorHighColor>\n            <indicatorLowColor>#C25454</indicatorLowColor>\n            <indicatorMiddleColor>#C2C254</indicatorMiddleColor>"
    return f"""
        <components>{chart}{extra}
            <componentType>{ctype_xml}</componentType>
            <displayUnits>Integer</displayUnits>
            <header>{e(header)}</header>
            <report>CuidaMais/{report}</report>
{'            <showValues>true</showValues>' + chr(10) + '            <sortBy>RowLabelAscending</sortBy>' + chr(10) if ctype in ('Donut', 'Column', 'Bar') else ''}            <title>{e(title)}</title>
        </components>"""

left = comp("Ocupacao_Atual", "Utentes internados", "Metric", "Ocupação") + comp("Utentes_Por_Dependencia", "Por nível de dependência", "Donut", "Dependência")
middle = comp("Ocorrencias_Por_Mes", "Ocorrências por mês", "Column", "Ocorrências") + comp("Quedas_Por_Local", "Quedas por local", "Bar", "Quedas")
right = comp("Utentes_Requerem_Atencao", "Requerem atenção", "Table", "Alertas") + comp("Avaliacoes_Risco_Elevado", "Avaliações com risco elevado", "Table", "Escalas")
w("dashboards/CuidaMais_Dashboards/CuidaMais_Visao_Direcao.dashboard-meta.xml", f"""
<Dashboard {NS}>
    <backgroundEndColor>#FFFFFF</backgroundEndColor>
    <backgroundFadeDirection>Diagonal</backgroundFadeDirection>
    <backgroundStartColor>#FFFFFF</backgroundStartColor>
    <dashboardType>SpecifiedUser</dashboardType>
    <description>Visão da direção: ocupação, dependência, ocorrências e alertas (dados fictícios).</description>
    <isGridLayout>false</isGridLayout>
    <leftSection>
        <columnSize>Medium</columnSize>{left}
    </leftSection>
    <middleSection>
        <columnSize>Medium</columnSize>{middle}
    </middleSection>
    <rightSection>
        <columnSize>Medium</columnSize>{right}
    </rightSection>
    <runningUser>user@example.com</runningUser>
    <textColor>#000000</textColor>
    <title>CuidaMais — Visão da Direção</title>
    <titleColor>#0B4F4F</titleColor>
    <titleSize>12</titleSize>
</Dashboard>""")
print("Relatórios e dashboard gerados")
