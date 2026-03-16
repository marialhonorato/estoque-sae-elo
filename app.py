import streamlit as st
import pandas as pd
from datetime import date, datetime
from db import (
    get_unidades, get_series, get_segmentos,
    get_estoque_central, get_saidas_por_unidade, get_resumo_unidades,
    registrar_recebimento, registrar_saida_unidade,
    get_historico_recebimentos, get_historico_saidas,
    editar_recebimento, excluir_recebimento,
    editar_saida, excluir_saida,
    get_alunos, adicionar_aluno, importar_alunos_csv,
    registrar_entregas_lote, get_alunos_com_status_entrega, get_entregas_alunos,
    atualizar_kit_esperado,
)

st.set_page_config(page_title="Estoque SAE — Colégio Elo", page_icon="📦", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
.stApp { font-family: 'Inter', sans-serif; }
.header-bar {
    background: linear-gradient(135deg, #1a5632, #2d6a4f);
    color: white; padding: 1.2rem 2rem; border-radius: 12px; margin-bottom: 1.5rem;
}
.header-bar h1 { color: white; font-size: 1.5rem; font-weight: 600; margin: 0; }
.header-bar p { color: #b7e4c7; font-size: 0.85rem; margin: 4px 0 0; }
.card-ok { background: #d4edda; border-left: 4px solid #28a745; padding: 12px 16px; border-radius: 8px; margin: 4px 0; }
.card-warn { background: #fff3cd; border-left: 4px solid #ffc107; padding: 12px 16px; border-radius: 8px; margin: 4px 0; }
.card-danger { background: #f8d7da; border-left: 4px solid #dc3545; padding: 12px 16px; border-radius: 8px; margin: 4px 0; }
</style>
""", unsafe_allow_html=True)

# ── Sidebar ──
with st.sidebar:
    st.markdown("## 📦 Estoque SAE")
    st.markdown("**Colégio Elo** · 2026")
    st.markdown("*Estoque central: Boa Viagem*")
    st.markdown("---")
    pagina = st.radio("Navegação", [
        "📊 Dashboard",
        "📥 Entrada no Estoque",
        "📤 Saída para Unidades",
        "🎒 Entrega por Aluno",
        "📋 Estoque Detalhado",
        "📑 Relatórios",
        "⚙️ Configuração",
    ], label_visibility="collapsed")
    st.markdown("---")
    st.caption(f"Atualizado: {datetime.now().strftime('%d/%m/%Y %H:%M')}")

unidades = get_unidades()


# ════════════════════════════════════════════
# DASHBOARD
# ════════════════════════════════════════════
if pagina == "📊 Dashboard":
    st.markdown("""
    <div class="header-bar">
        <h1>📦 Estoque SAE Digital — Colégio Elo</h1>
        <p>Estoque centralizado em Boa Viagem · Distribuição para 4 unidades · 2026</p>
    </div>
    """, unsafe_allow_html=True)

    estoque = get_estoque_central()
    total_esperado = sum(e["esperado_rede"] for e in estoque)
    total_recebido = sum(e["recebido"] for e in estoque)
    total_enviado = sum(e["enviado_unidades"] for e in estoque)
    total_em_bv = sum(e["em_estoque_bv"] for e in estoque)
    pct = round(total_recebido / total_esperado * 100, 1) if total_esperado > 0 else 0

    cols = st.columns(5)
    cols[0].metric("Esperado (rede)", f"{total_esperado:,}".replace(",", "."))
    cols[1].metric("Recebido em BV", f"{total_recebido:,}".replace(",", "."), f"{pct}%")
    cols[2].metric("Enviado às unidades", f"{total_enviado:,}".replace(",", "."))
    cols[3].metric("Em estoque (BV)", f"{total_em_bv:,}".replace(",", "."))
    cols[4].metric("Faltam receber", f"{max(0, total_esperado - total_recebido):,}".replace(",", "."))

    st.markdown("---")

    # Status por unidade
    st.subheader("Distribuição por Unidade")
    resumo = get_resumo_unidades()
    cols = st.columns(4)
    for i, r in enumerate(resumo):
        with cols[i]:
            emoji = "✅" if r["pct"] >= 100 else ("⚠️" if r["pct"] > 0 else "❌")
            st.metric(f"{emoji} {r['unidade']}", f"{r['pct']}%", f"{r['recebido']}/{r['esperado']} kits")

    st.markdown("---")

    # Gráfico
    st.subheader("Recebido vs. Esperado por Série")
    df_est = pd.DataFrame(estoque)
    if not df_est.empty:
        chart = df_est[["serie", "esperado_rede", "recebido"]].set_index("serie")
        chart.columns = ["Esperado", "Recebido"]
        st.bar_chart(chart, color=["#dee2e6", "#2d6a4f"])

    # Alertas
    pendentes = [e for e in estoque if e["status"] == "Pendente"]
    if pendentes:
        st.subheader("🚨 Séries sem nenhum recebimento")
        for e in pendentes:
            st.markdown(f'<div class="card-danger"><strong>{e["serie"]}</strong> ({e["segmento"]}) — Esperado: {e["esperado_rede"]} kits</div>', unsafe_allow_html=True)


# ════════════════════════════════════════════
# ENTRADA NO ESTOQUE (recebimento SAE → BV)
# ════════════════════════════════════════════
elif pagina == "📥 Entrada no Estoque":
    st.markdown("""
    <div class="header-bar">
        <h1>📥 Entrada no Estoque Central (Boa Viagem)</h1>
        <p>Registre a chegada de kits SAE Digital no estoque de Boa Viagem</p>
    </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns([1, 1])
    with col1:
        st.subheader("Registrar Entrada")
        segmento_sel = st.selectbox("Segmento", get_segmentos(), key="seg_ent")
        series_f = get_series(segmento_sel)
        serie_sel = st.selectbox("Série / Kit", series_f, format_func=lambda s: s["nome"], key=f"sr_ent_{segmento_sel}")
        with st.form("form_entrada"):
            quantidade = st.number_input("Quantidade de kits", min_value=1, value=1)
            data_rec = st.date_input("Data", value=date.today())
            responsavel = st.text_input("Responsável")
            nota = st.text_input("Nº nota/remessa (opcional)")
            obs = st.text_area("Observações (opcional)")
            if st.form_submit_button("✅ Registrar Entrada", use_container_width=True, type="primary"):
                registrar_recebimento(serie_sel["id"], quantidade, data_rec.isoformat(), responsavel, nota, obs)
                st.success(f"Entrada: {quantidade} kits de {serie_sel['nome']} em BV")
                st.rerun()

    with col2:
        st.subheader("Últimas Entradas")
        hist = get_historico_recebimentos()
        if hist:
            df = pd.DataFrame(hist)[["data", "serie", "segmento", "quantidade", "responsavel", "nota_remessa"]]
            df.columns = ["Data", "Série", "Segmento", "Qtd", "Responsável", "Nota"]
            st.dataframe(df.head(20), use_container_width=True, hide_index=True)

            # Editar/Excluir
            st.markdown("---")
            st.subheader("Editar / Excluir Entrada")
            opcoes = [f"#{h['id']} — {h['data']} — {h['serie']} — {h['quantidade']} kits" for h in hist]
            sel_idx = st.selectbox("Selecione a remessa", range(len(opcoes)), format_func=lambda i: opcoes[i], key="edit_rec")
            rec = hist[sel_idx]

            with st.form("form_editar_rec"):
                serie_atual = next((s for s in get_series() if s["id"] == rec["serie_id"]), None)
                st.text(f"Série: {rec['serie']}")
                ed_qtd = st.number_input("Quantidade", min_value=1, value=rec["quantidade"], key="ed_rec_q")
                ed_data = st.date_input("Data", value=date.fromisoformat(rec["data"]), key="ed_rec_d")
                ed_resp = st.text_input("Responsável", value=rec["responsavel"] or "", key="ed_rec_r")
                ed_nota = st.text_input("Nota/Remessa", value=rec["nota_remessa"] or "", key="ed_rec_n")
                ed_obs = st.text_area("Observações", value=rec["observacoes"] or "", key="ed_rec_o")

                c1, c2 = st.columns(2)
                salvar = c1.form_submit_button("💾 Salvar Alterações", use_container_width=True, type="primary")
                excluir = c2.form_submit_button("🗑️ Excluir Remessa", use_container_width=True)

                if salvar:
                    editar_recebimento(rec["id"], ed_qtd, ed_data.isoformat(), ed_resp, ed_nota, ed_obs)
                    st.success("Remessa atualizada!")
                    st.rerun()
                if excluir:
                    excluir_recebimento(rec["id"])
                    st.success("Remessa excluída!")
                    st.rerun()
        else:
            st.info("Nenhuma entrada registrada.")


# ════════════════════════════════════════════
# SAÍDA PARA UNIDADES (BV → unidade)
# ════════════════════════════════════════════
elif pagina == "📤 Saída para Unidades":
    st.markdown("""
    <div class="header-bar">
        <h1>📤 Saída do Estoque Central para Unidades</h1>
        <p>Registre o envio de kits de Boa Viagem para as outras unidades</p>
    </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns([1, 1])
    with col1:
        st.subheader("Registrar Saída")
        unidade_sel = st.selectbox("Unidade destino", unidades, format_func=lambda u: u["nome"], key="und_saida")
        segmento_sel_s = st.selectbox("Segmento", get_segmentos(), key="seg_saida")
        series_f = get_series(segmento_sel_s)
        serie_sel = st.selectbox("Série / Kit", series_f, format_func=lambda s: s["nome"], key=f"sr_saida_{segmento_sel_s}")
        with st.form("form_saida"):
            quantidade = st.number_input("Quantidade", min_value=1, value=1)
            data_saida = st.date_input("Data", value=date.today())
            responsavel = st.text_input("Responsável")
            obs = st.text_area("Observações (opcional)")
            if st.form_submit_button("📤 Registrar Saída", use_container_width=True, type="primary"):
                registrar_saida_unidade(unidade_sel["id"], serie_sel["id"], quantidade, data_saida.isoformat(), responsavel, obs)
                st.success(f"Saída: {quantidade} kits de {serie_sel['nome']} → {unidade_sel['nome']}")
                st.rerun()

    with col2:
        st.subheader("Últimas Saídas")
        hist = get_historico_saidas()
        if hist:
            df = pd.DataFrame(hist)[["data", "unidade", "serie", "quantidade", "responsavel"]]
            df.columns = ["Data", "Unidade", "Série", "Qtd", "Responsável"]
            st.dataframe(df.head(20), use_container_width=True, hide_index=True)

            # Editar/Excluir
            st.markdown("---")
            st.subheader("Editar / Excluir Saída")
            opcoes_s = [f"#{h['id']} — {h['data']} — {h['unidade']} — {h['serie']} — {h['quantidade']} kits" for h in hist]
            sel_s = st.selectbox("Selecione a saída", range(len(opcoes_s)), format_func=lambda i: opcoes_s[i], key="edit_saida")
            saida = hist[sel_s]

            with st.form("form_editar_saida"):
                st.text(f"Série: {saida['serie']}")
                ed_unid = st.selectbox("Unidade destino", unidades, format_func=lambda u: u["nome"],
                    index=next((i for i, u in enumerate(unidades) if u["id"] == saida["unidade_id"]), 0), key="ed_s_u")
                ed_qtd = st.number_input("Quantidade", min_value=1, value=saida["quantidade"], key="ed_s_q")
                ed_data = st.date_input("Data", value=date.fromisoformat(saida["data"]), key="ed_s_d")
                ed_resp = st.text_input("Responsável", value=saida["responsavel"] or "", key="ed_s_r")
                ed_obs = st.text_area("Observações", value=saida["observacoes"] or "", key="ed_s_o")

                c1, c2 = st.columns(2)
                salvar = c1.form_submit_button("💾 Salvar Alterações", use_container_width=True, type="primary")
                excluir = c2.form_submit_button("🗑️ Excluir Saída", use_container_width=True)

                if salvar:
                    editar_saida(saida["id"], ed_unid["id"], ed_qtd, ed_data.isoformat(), ed_resp, ed_obs)
                    st.success("Saída atualizada!")
                    st.rerun()
                if excluir:
                    excluir_saida(saida["id"])
                    st.success("Saída excluída!")
                    st.rerun()
        else:
            st.info("Nenhuma saída registrada.")


# ════════════════════════════════════════════
# ENTREGA POR ALUNO
# ════════════════════════════════════════════
elif pagina == "🎒 Entrega por Aluno":
    st.markdown("""
    <div class="header-bar">
        <h1>🎒 Entrega de Kits por Aluno</h1>
        <p>Controle individual: qual aluno recebeu o kit, quando e por quem</p>
    </div>
    """, unsafe_allow_html=True)

    tab1, tab2, tab3 = st.tabs(["📋 Controle de Entregas", "➕ Cadastrar Alunos", "📊 Relatório"])

    with tab1:
        col1, col2 = st.columns(2)
        with col1:
            unidade_sel = st.selectbox("Unidade", unidades, format_func=lambda u: u["nome"], key="ent_u")
        with col2:
            seg = st.selectbox("Segmento", get_segmentos(), key="ent_s")
        serie_sel = st.selectbox("Série", get_series(seg), format_func=lambda s: s["nome"], key=f"ent_sr_{seg}")

        if unidade_sel and serie_sel:
            alunos = get_alunos_com_status_entrega(unidade_sel["id"], serie_sel["id"])
            if not alunos:
                st.warning("Nenhum aluno cadastrado. Vá em 'Cadastrar Alunos'.")
            else:
                total = len(alunos)
                entregues = sum(1 for a in alunos if a["recebeu"])
                pct = round(entregues / total * 100) if total else 0

                cols = st.columns(3)
                cols[0].metric("Alunos", total)
                cols[1].metric("Entregues", entregues)
                cols[2].metric("Pendentes", total - entregues)
                st.progress(pct / 100)

                pendentes = [a for a in alunos if not a["recebeu"]]
                if pendentes:
                    with st.form("form_entrega"):
                        st.markdown(f"**Pendentes ({len(pendentes)}):**")
                        selecionados = []
                        for a in pendentes:
                            info = f"{a['nome']}"
                            if a["turma"]:
                                info += f" — Turma {a['turma']}"
                            if st.checkbox(info, key=f"chk_{a['id']}"):
                                selecionados.append(a["id"])
                        c1, c2 = st.columns(2)
                        data_ent = c1.date_input("Data", value=date.today(), key="dt_ent")
                        resp = c2.text_input("Entregue por", key="resp_ent")
                        if st.form_submit_button("✅ Registrar Entrega", use_container_width=True, type="primary"):
                            if selecionados:
                                registrar_entregas_lote(selecionados, unidade_sel["id"], serie_sel["id"], data_ent.isoformat(), resp)
                                st.success(f"Entrega registrada para {len(selecionados)} aluno(s)!")
                                st.rerun()
                            else:
                                st.warning("Selecione pelo menos um aluno.")
                else:
                    st.success("Todos os alunos receberam o kit!")

                receberam = [a for a in alunos if a["recebeu"]]
                if receberam:
                    with st.expander(f"✅ Já receberam ({len(receberam)})"):
                        for a in receberam:
                            st.markdown(f"- **{a['nome']}** {'— Turma '+a['turma'] if a['turma'] else ''} · {a['data_entrega']}")

    with tab2:
        method = st.radio("Método", ["Individual", "Em lote (colar lista)"], horizontal=True)
        if method == "Individual":
            with st.form("form_aluno"):
                c1, c2 = st.columns(2)
                u_cad = c1.selectbox("Unidade", unidades, format_func=lambda u: u["nome"], key="cu")
                seg_cad = c2.selectbox("Segmento", get_segmentos(), key="cs")
                sr_cad = st.selectbox("Série", get_series(seg_cad), format_func=lambda s: s["nome"], key=f"csr_{seg_cad}")
                nome = st.text_input("Nome do aluno")
                c1, c2 = st.columns(2)
                turma = c1.text_input("Turma")
                mat = c2.text_input("Matrícula (opcional)")
                if st.form_submit_button("➕ Cadastrar", use_container_width=True, type="primary"):
                    if nome.strip():
                        adicionar_aluno(nome.strip(), u_cad["id"], sr_cad["id"], turma, mat)
                        st.success(f"{nome} cadastrado!")
                        st.rerun()
        else:
            st.markdown("Cole a lista: `Nome, Turma, Matrícula` (um por linha). Turma e matrícula opcionais.")
            c1, c2 = st.columns(2)
            u_lote = c1.selectbox("Unidade", unidades, format_func=lambda u: u["nome"], key="lu")
            seg_lote = c2.selectbox("Segmento", get_segmentos(), key="ls")
            sr_lote = st.selectbox("Série", get_series(seg_lote), format_func=lambda s: s["nome"], key=f"lsr_{seg_lote}")
            lista = st.text_area("Lista de alunos", height=250)
            if st.button("➕ Importar", use_container_width=True, type="primary"):
                if lista.strip():
                    n = importar_alunos_csv(lista, u_lote["id"], sr_lote["id"])
                    st.success(f"{n} aluno(s) importados!")
                    st.rerun()

        st.markdown("---")
        st.subheader("Alunos Cadastrados")
        c1, c2 = st.columns(2)
        vu = c1.selectbox("Unidade", unidades, format_func=lambda u: u["nome"], key="vu")
        vs = c2.selectbox("Segmento", get_segmentos(), key="vs")
        vsr = st.selectbox("Série", get_series(vs), format_func=lambda s: s["nome"], key=f"vsr_{vs}")
        als = get_alunos(vu["id"], vsr["id"])
        if als:
            st.caption(f"{len(als)} aluno(s)")
            st.dataframe(pd.DataFrame(als)[["nome", "turma", "matricula"]].rename(columns={"nome": "Nome", "turma": "Turma", "matricula": "Matrícula"}), use_container_width=True, hide_index=True)
        else:
            st.info("Nenhum aluno nesta série/unidade.")

    with tab3:
        st.subheader("Relatório de Entregas")
        ru = st.selectbox("Unidade", [{"id": None, "nome": "Todas"}] + unidades, format_func=lambda u: u["nome"], key="ru")
        entregas = get_entregas_alunos(ru["id"] if ru["id"] else None)
        if entregas:
            df = pd.DataFrame(entregas)[["data", "aluno", "turma", "matricula", "unidade", "serie", "responsavel_entrega"]]
            df.columns = ["Data", "Aluno", "Turma", "Matrícula", "Unidade", "Série", "Entregue por"]
            st.dataframe(df, use_container_width=True, hide_index=True)
            st.markdown(f"**Total: {len(entregas)} entrega(s)**")
            st.download_button("📥 Exportar CSV", df.to_csv(index=False).encode("utf-8-sig"), "entregas_sae.csv", "text/csv")
        else:
            st.info("Nenhuma entrega registrada.")


# ════════════════════════════════════════════
# ESTOQUE DETALHADO
# ════════════════════════════════════════════
elif pagina == "📋 Estoque Detalhado":
    st.markdown("""
    <div class="header-bar">
        <h1>📋 Estoque Detalhado</h1>
        <p>Estoque central (BV) + distribuição por unidade</p>
    </div>
    """, unsafe_allow_html=True)

    tab1, tab2 = st.tabs(["🏢 Estoque Central (BV)", "🏫 Por Unidade"])

    with tab1:
        estoque = get_estoque_central()
        filtro = st.selectbox("Segmento", ["Todos"] + get_segmentos(), key="fc")
        if filtro != "Todos":
            estoque = [e for e in estoque if e["segmento"] == filtro]
        if estoque:
            df = pd.DataFrame(estoque)[["serie", "segmento", "esperado_rede", "recebido", "enviado_unidades", "em_estoque_bv", "faltante", "status"]]
            df.columns = ["Série", "Segmento", "Esperado (rede)", "Recebido", "Enviado", "Em BV", "Faltante", "Status"]
            def color_status(val):
                if val == "Completo": return "background-color: #d4edda; color: #155724"
                elif val == "Parcial": return "background-color: #fff3cd; color: #856404"
                else: return "background-color: #f8d7da; color: #721c24"
            st.dataframe(df.style.applymap(color_status, subset=["Status"]), use_container_width=True, hide_index=True)
            st.download_button("📥 Exportar CSV", df.to_csv(index=False).encode("utf-8-sig"), "estoque_central.csv", "text/csv")

    with tab2:
        filtro_u = st.selectbox("Unidade", unidades, format_func=lambda u: u["nome"], key="fu")
        saidas = [s for s in get_saidas_por_unidade() if s["unidade"] == filtro_u["nome"] and s["esperado"] > 0]
        if saidas:
            df = pd.DataFrame(saidas)[["serie", "segmento", "esperado", "recebido_da_central", "faltante", "status"]]
            df.columns = ["Série", "Segmento", "Esperado", "Recebido da Central", "Faltante", "Status"]
            def color_status2(val):
                if val == "Completo": return "background-color: #d4edda; color: #155724"
                elif val == "Parcial": return "background-color: #fff3cd; color: #856404"
                elif val == "Pendente": return "background-color: #f8d7da; color: #721c24"
                return ""
            st.dataframe(df.style.applymap(color_status2, subset=["Status"]), use_container_width=True, hide_index=True)


# ════════════════════════════════════════════
# RELATÓRIOS
# ════════════════════════════════════════════
elif pagina == "📑 Relatórios":
    st.markdown("""
    <div class="header-bar">
        <h1>📑 Relatórios</h1>
        <p>Exporte dados do estoque SAE</p>
    </div>
    """, unsafe_allow_html=True)

    tipo = st.selectbox("Tipo", ["Estoque Central", "Distribuição por Unidade", "Entradas", "Saídas", "Entregas por Aluno"])

    if tipo == "Estoque Central":
        df = pd.DataFrame(get_estoque_central())[["serie", "segmento", "esperado_rede", "recebido", "enviado_unidades", "em_estoque_bv", "faltante", "status"]]
        df.columns = ["Série", "Segmento", "Esperado", "Recebido", "Enviado", "Em BV", "Faltante", "Status"]
    elif tipo == "Distribuição por Unidade":
        data = [s for s in get_saidas_por_unidade() if s["esperado"] > 0]
        df = pd.DataFrame(data)[["unidade", "serie", "segmento", "esperado", "recebido_da_central", "faltante", "status"]]
        df.columns = ["Unidade", "Série", "Segmento", "Esperado", "Recebido", "Faltante", "Status"]
    elif tipo == "Entradas":
        data = get_historico_recebimentos()
        if data:
            df = pd.DataFrame(data)[["data", "serie", "quantidade", "responsavel", "nota_remessa"]]
            df.columns = ["Data", "Série", "Qtd", "Responsável", "Nota"]
        else:
            st.info("Nenhuma entrada."); df = None
    elif tipo == "Saídas":
        data = get_historico_saidas()
        if data:
            df = pd.DataFrame(data)[["data", "unidade", "serie", "quantidade", "responsavel"]]
            df.columns = ["Data", "Unidade", "Série", "Qtd", "Responsável"]
        else:
            st.info("Nenhuma saída."); df = None
    elif tipo == "Entregas por Aluno":
        data = get_entregas_alunos()
        if data:
            df = pd.DataFrame(data)[["data", "aluno", "turma", "unidade", "serie", "responsavel_entrega"]]
            df.columns = ["Data", "Aluno", "Turma", "Unidade", "Série", "Entregue por"]
        else:
            st.info("Nenhuma entrega."); df = None

    if 'df' in dir() and df is not None:
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.download_button("📥 Exportar CSV", df.to_csv(index=False).encode("utf-8-sig"), f"relatorio_{tipo.lower().replace(' ','_')}.csv", "text/csv")


# ════════════════════════════════════════════
# CONFIGURAÇÃO
# ════════════════════════════════════════════
elif pagina == "⚙️ Configuração":
    st.markdown("""
    <div class="header-bar">
        <h1>⚙️ Configuração</h1>
        <p>Ajuste kits esperados por unidade/série</p>
    </div>
    """, unsafe_allow_html=True)

    unidade_cfg = st.selectbox("Unidade", unidades, format_func=lambda u: u["nome"], key="cfg_u")
    saidas = [s for s in get_saidas_por_unidade() if s["unidade"] == unidade_cfg["nome"]]

    for seg in get_segmentos():
        items = [s for s in saidas if s["segmento"] == seg]
        if items:
            st.markdown(f"**{seg}**")
            for e in items:
                c1, c2, c3 = st.columns([2, 1, 1])
                c1.text(e["serie"])
                novo = c2.number_input(f"Esp. {e['serie']}", min_value=0, value=e["esperado"], key=f"cfg_{e['unidade_id']}_{e['serie_id']}", label_visibility="collapsed")
                if novo != e["esperado"]:
                    if c3.button("💾", key=f"sv_{e['unidade_id']}_{e['serie_id']}"):
                        atualizar_kit_esperado(e["serie_id"], e["unidade_id"], novo)
                        st.success(f"{e['serie']} → {novo}")
                        st.rerun()
