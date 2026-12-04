#!/usr/bin/env python3
"""Gera dados 100% FICTÍCIOS para demonstração (CSV para o Data Import Wizard + JSON para `sf data import tree`)."""
import csv, json, os
BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
os.makedirs(os.path.join(BASE, "tree"), exist_ok=True)

utentes = [
 # nome, processo, sns, nasc, sexo, admissao, prev_alta, alta, estado, tip, quarto, familiar, contacto
 ("Maria Albertina Duarte", "UCC-2026-001", "900000001", "1938-04-12", "Feminino", "2026-03-02", "2026-12-04", "", "Internado", "ULDM", "101-A", "Rui Duarte (filho)", "+351 910 000 001"),
 ("José Fernandes Lopes", "UCC-2026-002", "900000002", "1945-09-30", "Masculino", "2026-04-15", "2027-01-20", "", "Internado", "ULDM", "101-B", "Ana Lopes (filha)", "+351 910 000 002"),
 ("Albertina Rosa Mendes", "UCC-2026-003", "900000003", "1934-01-22", "Feminino", "2026-05-10", "2026-12-07", "", "Internado", "ULDM", "102-A", "Carla Mendes (neta)", "+351 910 000 003"),
 ("Manuel Joaquim Sequeira", "UCC-2026-004", "900000004", "1941-07-03", "Masculino", "2026-06-01", "2026-11-15", "2026-11-14", "Alta", "ULDM", "102-B", "Teresa Sequeira (esposa)", "+351 910 000 004"),
 ("Deolinda Graça Pires", "UCC-2026-005", "900000005", "1950-11-18", "Feminino", "2026-07-20", "2027-02-10", "", "Internado", "ULDM", "103-A", "Paulo Pires (filho)", "+351 910 000 005"),
 ("António Carlos Viegas", "UCC-2026-006", "900000006", "1939-02-27", "Masculino", "2026-08-05", "2027-01-05", "", "Internado", "ULDM", "103-B", "Sofia Viegas (filha)", "+351 910 000 006"),
 ("Florinda Assunção Gomes", "UCC-2026-007", "900000007", "1936-06-09", "Feminino", "2026-02-11", "2026-10-30", "2026-10-02", "Obito", "ULDM", "104-A", "Luís Gomes (filho)", "+351 910 000 007"),
 ("Joaquim Pedro Cavaco", "UCC-2026-008", "900000008", "1947-12-01", "Masculino", "2026-09-14", "2027-03-01", "", "Internado", "ULDM", "104-B", "Marta Cavaco (sobrinha)", "+351 910 000 008"),
 ("Isaura Maria Correia", "UCC-2026-009", "900000009", "1943-03-16", "Feminino", "2026-10-01", "2026-11-25", "2026-11-20", "Transferido", "ULDM", "105-A", "Nuno Correia (filho)", "+351 910 000 009"),
 ("Ernesto Silva Martins", "UCC-2026-010", "900000010", "1952-08-21", "Masculino", "2026-11-26", "2027-05-26", "", "Em_Avaliacao", "ULDM", "105-B", "Rita Martins (filha)", "+351 910 000 010"),
]
# processo, tipo, data, pontuacao, obs
avaliacoes = [
 ("UCC-2026-001", "Barthel", "2026-03-03", 35, "Dependente nas transferências e higiene."),
 ("UCC-2026-001", "Morse", "2026-03-03", 55, "Marcha instável, usa andarilho."),
 ("UCC-2026-001", "Braden", "2026-03-03", 15, "Mobilidade reduzida no leito."),
 ("UCC-2026-002", "Barthel", "2026-04-16", 65, ""),
 ("UCC-2026-002", "Morse", "2026-04-16", 30, ""),
 ("UCC-2026-003", "Barthel", "2026-05-11", 15, "Acamada."),
 ("UCC-2026-003", "Braden", "2026-05-11", 11, "Risco elevado - plano de posicionamentos."),
 ("UCC-2026-005", "Barthel", "2026-07-21", 80, ""),
 ("UCC-2026-006", "Barthel", "2026-08-06", 45, ""),
 ("UCC-2026-006", "Morse", "2026-08-06", 60, "Duas quedas no domicílio antes da admissão."),
 ("UCC-2026-008", "Barthel", "2026-09-15", 55, ""),
 ("UCC-2026-008", "Braden", "2026-09-15", 18, ""),
 ("UCC-2026-001", "Barthel", "2026-09-01", 40, "Reavaliação: ligeira melhoria."),
]
# processo, tipo, datahora, gravidade, local, descricao, acoes, medico, familia
ocorrencias = [
 ("UCC-2026-001", "Queda", "2026-06-12T03:40:00.000Z", "Ligeira", "Quarto", "Encontrada no chão junto à cama durante a noite.", "Avaliação de sinais vitais, gelo no joelho.", "true", "true"),
 ("UCC-2026-006", "Queda", "2026-08-29T15:10:00.000Z", "Sem_Dano", "Casa_Banho", "Escorregou ao levantar-se da sanita.", "Observação, reforço de ensino sobre campainha.", "true", "true"),
 ("UCC-2026-006", "Queda", "2026-10-03T07:25:00.000Z", "Moderada", "Corredor", "Queda com traumatismo do punho.", "Imobilização, contacto médico, RX.", "true", "true"),
 ("UCC-2026-003", "Ulcera_Pressao", "2026-07-02T10:00:00.000Z", "Ligeira", "Quarto", "Úlcera categoria 1 na região sagrada.", "Reforço de posicionamentos 2/2h, colchão de pressão alterna.", "true", "false"),
 ("UCC-2026-002", "Agitacao", "2026-09-18T21:30:00.000Z", "Sem_Dano", "Sala_Comum", "Agitação psicomotora ao fim do dia.", "Contenção verbal, ambiente calmo.", "false", "false"),
 ("UCC-2026-008", "Queda", "2026-11-08T12:05:00.000Z", "Sem_Dano", "Refeitorio", "Deslizou da cadeira durante a refeição.", "Reposicionamento, vigilância.", "true", "true"),
 ("UCC-2026-005", "Erro_Medicacao", "2026-10-22T09:00:00.000Z", "Sem_Dano", "Quarto", "Dose da manhã administrada com 1h de atraso.", "Registo e notificação interna.", "true", "false"),
]

def wcsv(name, header, rows):
    with open(os.path.join(BASE, name), "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f); wr.writerow(header); wr.writerows(rows)

wcsv("utentes.csv", ["Name", "Numero_Processo__c", "Numero_SNS__c", "Data_Nascimento__c", "Sexo__c", "Data_Admissao__c", "Data_Prevista_Alta__c",
                     "Data_Alta__c", "Estado__c", "Tipologia__c", "Quarto_Cama__c", "Familiar_Referencia__c", "Contacto_Familiar__c"], utentes)
wcsv("avaliacoes.csv", ["Utente_Numero_Processo", "Tipo_Avaliacao__c", "Data_Avaliacao__c", "Pontuacao__c", "Observacoes__c"], avaliacoes)
wcsv("ocorrencias.csv", ["Utente_Numero_Processo", "Tipo__c", "Data_Hora__c", "Gravidade__c", "Local__c", "Descricao__c", "Acoes_Imediatas__c",
                         "Medico_Informado__c", "Familia_Informada__c"], ocorrencias)

ref = {u[1]: f"UtenteRef{i+1}" for i, u in enumerate(utentes)}
urecs = []
for i, u in enumerate(utentes):
    r = {"attributes": {"type": "Utente__c", "referenceId": ref[u[1]]}, "Name": u[0], "Numero_Processo__c": u[1], "Numero_SNS__c": u[2],
         "Data_Nascimento__c": u[3], "Sexo__c": u[4], "Data_Admissao__c": u[5], "Data_Prevista_Alta__c": u[6], "Estado__c": u[8],
         "Tipologia__c": u[9], "Quarto_Cama__c": u[10], "Familiar_Referencia__c": u[11], "Contacto_Familiar__c": u[12], "Consentimento_RGPD__c": True}
    if u[7]:
        r["Data_Alta__c"] = u[7]
    urecs.append(r)
arecs = [{"attributes": {"type": "Avaliacao__c", "referenceId": f"AvRef{i+1}"}, "Utente__c": "@" + ref[a[0]], "Tipo_Avaliacao__c": a[1],
          "Data_Avaliacao__c": a[2], "Pontuacao__c": a[3], "Observacoes__c": a[4]} for i, a in enumerate(avaliacoes)]
orecs = [{"attributes": {"type": "Ocorrencia__c", "referenceId": f"OcRef{i+1}"}, "Utente__c": "@" + ref[o[0]], "Tipo__c": o[1], "Data_Hora__c": o[2],
          "Gravidade__c": o[3], "Local__c": o[4], "Descricao__c": o[5], "Acoes_Imediatas__c": o[6], "Medico_Informado__c": o[7] == "true",
          "Familia_Informada__c": o[8] == "true"} for i, o in enumerate(ocorrencias)]
for name, recs in [("Utente__c.json", urecs), ("Avaliacao__c.json", arecs), ("Ocorrencia__c.json", orecs)]:
    json.dump({"records": recs}, open(os.path.join(BASE, "tree", name), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
json.dump([
    {"sobject": "Utente__c", "saveRefs": True, "resolveRefs": False, "files": ["Utente__c.json"]},
    {"sobject": "Avaliacao__c", "saveRefs": False, "resolveRefs": True, "files": ["Avaliacao__c.json"]},
    {"sobject": "Ocorrencia__c", "saveRefs": False, "resolveRefs": True, "files": ["Ocorrencia__c.json"]},
], open(os.path.join(BASE, "tree", "plano-importacao.json"), "w"), indent=2)
print("Dados de exemplo gerados em", os.path.normpath(BASE))
