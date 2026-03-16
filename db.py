"""Banco de dados SQLite — Estoque SAE centralizado em Boa Viagem."""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "estoque_sae.db"


def get_conn():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_conn()
    c = conn.cursor()

    c.executescript("""
    CREATE TABLE IF NOT EXISTS unidades (
        id INTEGER PRIMARY KEY,
        nome TEXT NOT NULL UNIQUE
    );

    CREATE TABLE IF NOT EXISTS series (
        id INTEGER PRIMARY KEY,
        nome TEXT NOT NULL,
        segmento TEXT NOT NULL,
        ordem INTEGER DEFAULT 0
    );

    -- Kits esperados por série (total da rede, baseado nas matrículas)
    CREATE TABLE IF NOT EXISTS kits_esperados (
        id INTEGER PRIMARY KEY,
        serie_id INTEGER NOT NULL,
        unidade_id INTEGER NOT NULL,
        quantidade INTEGER NOT NULL DEFAULT 0,
        ano_letivo TEXT NOT NULL DEFAULT '2026',
        FOREIGN KEY (serie_id) REFERENCES series(id),
        FOREIGN KEY (unidade_id) REFERENCES unidades(id),
        UNIQUE(serie_id, unidade_id, ano_letivo)
    );

    -- Recebimento no estoque central (BV)
    CREATE TABLE IF NOT EXISTS recebimentos (
        id INTEGER PRIMARY KEY,
        serie_id INTEGER NOT NULL,
        quantidade INTEGER NOT NULL,
        data TEXT NOT NULL,
        responsavel TEXT,
        nota_remessa TEXT,
        observacoes TEXT,
        created_at TEXT DEFAULT (datetime('now', 'localtime')),
        FOREIGN KEY (serie_id) REFERENCES series(id)
    );

    -- Saída do estoque central para uma unidade
    CREATE TABLE IF NOT EXISTS saidas_unidade (
        id INTEGER PRIMARY KEY,
        unidade_id INTEGER NOT NULL,
        serie_id INTEGER NOT NULL,
        quantidade INTEGER NOT NULL,
        data TEXT NOT NULL,
        responsavel TEXT,
        observacoes TEXT,
        created_at TEXT DEFAULT (datetime('now', 'localtime')),
        FOREIGN KEY (unidade_id) REFERENCES unidades(id),
        FOREIGN KEY (serie_id) REFERENCES series(id)
    );

    -- Alunos
    CREATE TABLE IF NOT EXISTS alunos (
        id INTEGER PRIMARY KEY,
        nome TEXT NOT NULL,
        unidade_id INTEGER NOT NULL,
        serie_id INTEGER NOT NULL,
        turma TEXT,
        matricula TEXT,
        FOREIGN KEY (unidade_id) REFERENCES unidades(id),
        FOREIGN KEY (serie_id) REFERENCES series(id)
    );

    -- Entrega individual ao aluno
    CREATE TABLE IF NOT EXISTS entregas_alunos (
        id INTEGER PRIMARY KEY,
        aluno_id INTEGER NOT NULL,
        unidade_id INTEGER NOT NULL,
        serie_id INTEGER NOT NULL,
        data TEXT NOT NULL,
        responsavel_entrega TEXT,
        observacoes TEXT,
        created_at TEXT DEFAULT (datetime('now', 'localtime')),
        FOREIGN KEY (aluno_id) REFERENCES alunos(id),
        FOREIGN KEY (unidade_id) REFERENCES unidades(id),
        FOREIGN KEY (serie_id) REFERENCES series(id)
    );
    """)

    # ── Dados iniciais ──
    unidades = ["Boa Viagem", "Jaboatão", "Paulista", "Cordeiro"]
    for u in unidades:
        c.execute("INSERT OR IGNORE INTO unidades (nome) VALUES (?)", (u,))

    series_data = [
        ("Infantil II", "Ed. Infantil", 1), ("Infantil III", "Ed. Infantil", 2),
        ("Infantil IV", "Ed. Infantil", 3), ("Infantil V", "Ed. Infantil", 4),
        ("1º Ano", "Fund. I", 5), ("2º Ano", "Fund. I", 6),
        ("3º Ano", "Fund. I", 7), ("4º Ano", "Fund. I", 8), ("5º Ano", "Fund. I", 9),
        ("6º Ano", "Fund. II", 10), ("7º Ano", "Fund. II", 11),
        ("8º Ano", "Fund. II", 12), ("9º Ano", "Fund. II", 13),
        ("1ª Série EM", "Ens. Médio", 14), ("2ª Série EM", "Ens. Médio", 15),
        ("3ª Série EM", "Ens. Médio", 16),
    ]
    for nome, seg, ordem in series_data:
        c.execute("INSERT OR IGNORE INTO series (nome, segmento, ordem) VALUES (?, ?, ?)", (nome, seg, ordem))

    # Matrículas 2026 por unidade/série → kits esperados
    matriculas = {
        "Boa Viagem": {
            "Infantil II": 17, "Infantil III": 28, "Infantil IV": 43, "Infantil V": 49,
            "1º Ano": 65, "2º Ano": 81, "3º Ano": 63, "4º Ano": 58, "5º Ano": 93,
            "6º Ano": 117, "7º Ano": 85, "8º Ano": 98, "9º Ano": 102,
            "1ª Série EM": 113, "2ª Série EM": 100, "3ª Série EM": 63,
        },
        "Jaboatão": {
            "Infantil II": 18, "Infantil III": 38, "Infantil IV": 33, "Infantil V": 35,
            "1º Ano": 40, "2º Ano": 68, "3º Ano": 64, "4º Ano": 62, "5º Ano": 86,
            "6º Ano": 92, "7º Ano": 110, "8º Ano": 112, "9º Ano": 91,
            "1ª Série EM": 113, "2ª Série EM": 106, "3ª Série EM": 102,
        },
        "Paulista": {
            "Infantil II": 11, "Infantil III": 30, "Infantil IV": 20, "Infantil V": 44,
            "1º Ano": 33, "2º Ano": 59, "3º Ano": 63, "4º Ano": 36, "5º Ano": 54,
            "6º Ano": 97, "7º Ano": 66, "8º Ano": 94, "9º Ano": 54,
            "1ª Série EM": 80, "2ª Série EM": 65, "3ª Série EM": 48,
        },
        "Cordeiro": {
            "Infantil II": 9, "Infantil III": 18, "Infantil IV": 19, "Infantil V": 38,
            "1º Ano": 50, "2º Ano": 52, "3º Ano": 45, "4º Ano": 50, "5º Ano": 60,
            "6º Ano": 70, "7º Ano": 89, "8º Ano": 49, "9º Ano": 77,
            "1ª Série EM": 42, "2ª Série EM": 46, "3ª Série EM": 12,
        },
    }

    for unidade_nome, series_dict in matriculas.items():
        uid = c.execute("SELECT id FROM unidades WHERE nome = ?", (unidade_nome,)).fetchone()
        if not uid:
            continue
        uid = uid[0]
        for serie_nome, qtd in series_dict.items():
            sid = c.execute("SELECT id FROM series WHERE nome = ?", (serie_nome,)).fetchone()
            if not sid:
                continue
            sid = sid[0]
            c.execute(
                "INSERT OR IGNORE INTO kits_esperados (serie_id, unidade_id, quantidade, ano_letivo) VALUES (?, ?, ?, '2026')",
                (sid, uid, qtd),
            )

    conn.commit()
    conn.close()


# ════════════════════════════════════════════
# CONSULTAS
# ════════════════════════════════════════════

def get_unidades():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM unidades ORDER BY id").fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_series(segmento=None):
    conn = get_conn()
    if segmento:
        rows = conn.execute("SELECT * FROM series WHERE segmento = ? ORDER BY ordem", (segmento,)).fetchall()
    else:
        rows = conn.execute("SELECT * FROM series ORDER BY ordem").fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_segmentos():
    return ["Ed. Infantil", "Fund. I", "Fund. II", "Ens. Médio"]


def get_estoque_central():
    """Estoque central (BV): por série → esperado total da rede, recebido, enviado, em estoque."""
    conn = get_conn()
    rows = conn.execute("""
        SELECT
            s.id as serie_id, s.nome as serie, s.segmento, s.ordem,
            (SELECT COALESCE(SUM(ke.quantidade), 0) FROM kits_esperados ke WHERE ke.serie_id = s.id) as esperado_rede,
            COALESCE((SELECT SUM(r.quantidade) FROM recebimentos r WHERE r.serie_id = s.id), 0) as recebido,
            COALESCE((SELECT SUM(su.quantidade) FROM saidas_unidade su WHERE su.serie_id = s.id), 0) as enviado_unidades
        FROM series s
        ORDER BY s.ordem
    """).fetchall()
    conn.close()

    result = []
    for r in rows:
        d = dict(r)
        d["em_estoque_bv"] = d["recebido"] - d["enviado_unidades"]
        d["faltante"] = max(0, d["esperado_rede"] - d["recebido"])
        if d["recebido"] >= d["esperado_rede"]:
            d["status"] = "Completo"
        elif d["recebido"] > 0:
            d["status"] = "Parcial"
        else:
            d["status"] = "Pendente"
        result.append(d)
    return result


def get_saidas_por_unidade():
    """Quanto cada unidade recebeu do estoque central, por série."""
    conn = get_conn()
    rows = conn.execute("""
        SELECT
            u.id as unidade_id, u.nome as unidade,
            s.id as serie_id, s.nome as serie, s.segmento, s.ordem,
            COALESCE(ke.quantidade, 0) as esperado,
            COALESCE((SELECT SUM(su.quantidade) FROM saidas_unidade su WHERE su.unidade_id = u.id AND su.serie_id = s.id), 0) as recebido_da_central
        FROM unidades u
        CROSS JOIN series s
        LEFT JOIN kits_esperados ke ON ke.unidade_id = u.id AND ke.serie_id = s.id AND ke.ano_letivo = '2026'
        ORDER BY u.nome, s.ordem
    """).fetchall()
    conn.close()

    result = []
    for r in rows:
        d = dict(r)
        d["faltante"] = max(0, d["esperado"] - d["recebido_da_central"])
        if d["esperado"] == 0:
            d["status"] = "—"
        elif d["recebido_da_central"] >= d["esperado"]:
            d["status"] = "Completo"
        elif d["recebido_da_central"] > 0:
            d["status"] = "Parcial"
        else:
            d["status"] = "Pendente"
        result.append(d)
    return result


def get_resumo_unidades():
    """Resumo por unidade: total esperado, recebido da central, %."""
    saidas = get_saidas_por_unidade()
    resumo = {}
    for r in saidas:
        u = r["unidade"]
        if u not in resumo:
            resumo[u] = {"unidade": u, "esperado": 0, "recebido": 0, "faltante": 0}
        resumo[u]["esperado"] += r["esperado"]
        resumo[u]["recebido"] += r["recebido_da_central"]
        resumo[u]["faltante"] += r["faltante"]

    for u in resumo.values():
        u["pct"] = round(u["recebido"] / u["esperado"] * 100, 1) if u["esperado"] > 0 else 0
    return list(resumo.values())


# ════════════════════════════════════════════
# INSERÇÕES
# ════════════════════════════════════════════

def registrar_recebimento(serie_id, quantidade, data, responsavel="", nota_remessa="", observacoes=""):
    conn = get_conn()
    conn.execute(
        "INSERT INTO recebimentos (serie_id, quantidade, data, responsavel, nota_remessa, observacoes) VALUES (?, ?, ?, ?, ?, ?)",
        (serie_id, quantidade, data, responsavel, nota_remessa, observacoes),
    )
    conn.commit()
    conn.close()


def registrar_saida_unidade(unidade_id, serie_id, quantidade, data, responsavel="", observacoes=""):
    conn = get_conn()
    conn.execute(
        "INSERT INTO saidas_unidade (unidade_id, serie_id, quantidade, data, responsavel, observacoes) VALUES (?, ?, ?, ?, ?, ?)",
        (unidade_id, serie_id, quantidade, data, responsavel, observacoes),
    )
    conn.commit()
    conn.close()


def get_historico_recebimentos():
    conn = get_conn()
    rows = conn.execute("""
        SELECT r.*, s.nome as serie, s.segmento
        FROM recebimentos r JOIN series s ON s.id = r.serie_id
        ORDER BY r.data DESC, r.created_at DESC
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_historico_saidas(unidade_id=None):
    conn = get_conn()
    query = """
        SELECT su.*, u.nome as unidade, s.nome as serie, s.segmento
        FROM saidas_unidade su
        JOIN unidades u ON u.id = su.unidade_id
        JOIN series s ON s.id = su.serie_id
    """
    params = []
    if unidade_id:
        query += " WHERE su.unidade_id = ?"
        params.append(unidade_id)
    query += " ORDER BY su.data DESC, su.created_at DESC"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ── Alunos ──

def get_alunos(unidade_id=None, serie_id=None):
    conn = get_conn()
    query = """
        SELECT a.*, u.nome as unidade, s.nome as serie, s.segmento
        FROM alunos a JOIN unidades u ON u.id = a.unidade_id JOIN series s ON s.id = a.serie_id
        WHERE 1=1
    """
    params = []
    if unidade_id:
        query += " AND a.unidade_id = ?"; params.append(unidade_id)
    if serie_id:
        query += " AND a.serie_id = ?"; params.append(serie_id)
    query += " ORDER BY a.nome"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def adicionar_aluno(nome, unidade_id, serie_id, turma="", matricula=""):
    conn = get_conn()
    conn.execute(
        "INSERT INTO alunos (nome, unidade_id, serie_id, turma, matricula) VALUES (?, ?, ?, ?, ?)",
        (nome, unidade_id, serie_id, turma, matricula),
    )
    conn.commit()
    conn.close()


def importar_alunos_csv(csv_text, unidade_id, serie_id):
    import csv, io
    reader = csv.reader(io.StringIO(csv_text))
    count = 0
    conn = get_conn()
    for row in reader:
        if not row or not row[0].strip():
            continue
        nome = row[0].strip()
        turma = row[1].strip() if len(row) > 1 else ""
        matricula = row[2].strip() if len(row) > 2 else ""
        conn.execute(
            "INSERT INTO alunos (nome, unidade_id, serie_id, turma, matricula) VALUES (?, ?, ?, ?, ?)",
            (nome, unidade_id, serie_id, turma, matricula),
        )
        count += 1
    conn.commit()
    conn.close()
    return count


def registrar_entregas_lote(aluno_ids, unidade_id, serie_id, data, responsavel=""):
    conn = get_conn()
    for aid in aluno_ids:
        conn.execute(
            "INSERT INTO entregas_alunos (aluno_id, unidade_id, serie_id, data, responsavel_entrega) VALUES (?, ?, ?, ?, ?)",
            (aid, unidade_id, serie_id, data, responsavel),
        )
    conn.commit()
    conn.close()


def get_alunos_com_status_entrega(unidade_id, serie_id):
    conn = get_conn()
    rows = conn.execute("""
        SELECT a.id, a.nome, a.turma, a.matricula,
            CASE WHEN EXISTS (SELECT 1 FROM entregas_alunos ea WHERE ea.aluno_id = a.id) THEN 1 ELSE 0 END as recebeu,
            (SELECT ea.data FROM entregas_alunos ea WHERE ea.aluno_id = a.id ORDER BY ea.data DESC LIMIT 1) as data_entrega
        FROM alunos a
        WHERE a.unidade_id = ? AND a.serie_id = ?
        ORDER BY a.nome
    """, (unidade_id, serie_id)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_entregas_alunos(unidade_id=None):
    conn = get_conn()
    query = """
        SELECT ea.*, a.nome as aluno, a.turma, a.matricula, u.nome as unidade, s.nome as serie
        FROM entregas_alunos ea
        JOIN alunos a ON a.id = ea.aluno_id
        JOIN unidades u ON u.id = ea.unidade_id
        JOIN series s ON s.id = ea.serie_id
    """
    params = []
    if unidade_id:
        query += " WHERE ea.unidade_id = ?"; params.append(unidade_id)
    query += " ORDER BY ea.data DESC, a.nome"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def editar_recebimento(rec_id, quantidade, data, responsavel, nota_remessa, observacoes):
    conn = get_conn()
    conn.execute(
        "UPDATE recebimentos SET quantidade=?, data=?, responsavel=?, nota_remessa=?, observacoes=? WHERE id=?",
        (quantidade, data, responsavel, nota_remessa, observacoes, rec_id),
    )
    conn.commit()
    conn.close()

def excluir_recebimento(rec_id):
    conn = get_conn()
    conn.execute("DELETE FROM recebimentos WHERE id = ?", (rec_id,))
    conn.commit()
    conn.close()

def editar_saida(saida_id, unidade_id, quantidade, data, responsavel, observacoes):
    conn = get_conn()
    conn.execute(
        "UPDATE saidas_unidade SET unidade_id=?, quantidade=?, data=?, responsavel=?, observacoes=? WHERE id=?",
        (unidade_id, quantidade, data, responsavel, observacoes, saida_id),
    )
    conn.commit()
    conn.close()

def excluir_saida(saida_id):
    conn = get_conn()
    conn.execute("DELETE FROM saidas_unidade WHERE id = ?", (saida_id,))
    conn.commit()
    conn.close()


def atualizar_kit_esperado(serie_id, unidade_id, quantidade):
    conn = get_conn()
    conn.execute(
        "UPDATE kits_esperados SET quantidade = ? WHERE serie_id = ? AND unidade_id = ? AND ano_letivo = '2026'",
        (quantidade, serie_id, unidade_id),
    )
    conn.commit()
    conn.close()


init_db()
