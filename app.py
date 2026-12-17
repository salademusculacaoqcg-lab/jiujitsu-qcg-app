import os
import streamlit as st
import pandas as pd
from datetime import date
import hashlib
from supabase import create_client, Client

st.set_page_config(
    page_title="Jiu-Jitsu QCG / PMMG",
    page_icon="logo_qcg.jpeg" if os.path.exists("logo_qcg.jpeg") else "🥋",
    layout="wide"
)

# --- CREDENCIAIS DO PROJETO SUPABASE (jiujitsu-qcg) ---
SUPABASE_URL = "https://upackqjgbxffqtwzdeqd.supabase.co"
SUPABASE_KEY = "sb_publishable_i78U596NoNVIKQNdJqP2IQ_YkLo6EPC"

@st.cache_resource
def obter_supabase() -> Client:
    return create_client(SUPABASE_URL, SUPABASE_KEY)

supabase = obter_supabase()

SENHA_PADRAO_INICIAL = "pmmg123"
ARQUIVO_LOGO = "logo_qcg.jpeg"

HORARIOS_PADRAO = [
    "07h00 às 08h15 (Sem TFM)",
    "18h30 às 19h45",
    "Outro horário..."
]

# --- TABELA DE PROGRESSÃO (AULAS POR GRAU + TOTAL DA FAIXA + CARÊNCIA IBJJF) ---
REGRAS_GRADUACAO = {
    "Faixa Branca": {
        "aulas_por_degrau": 30,
        "troca_aulas": 150,
        "proxima_faixa": "Faixa Azul",
        "dias_minimos_ibjjf": 0,
        "texto_ibjjf": "Sem carência mínima obrigatória (critério do instrutor)"
    },
    "Faixa Azul": {
        "aulas_por_degrau": 65,
        "troca_aulas": 325,
        "proxima_faixa": "Faixa Roxa",
        "dias_minimos_ibjjf": 730,
        "texto_ibjjf": "2 anos (730 dias) mínimos na Faixa Azul"
    },
    "Faixa Roxa": {
        "aulas_por_degrau": 75,
        "troca_aulas": 375,
        "proxima_faixa": "Faixa Marrom",
        "dias_minimos_ibjjf": 547,
        "texto_ibjjf": "1 ano e 6 meses (547 dias) mínimos na Faixa Roxa"
    },
    "Faixa Marrom": {
        "aulas_por_degrau": 75,
        "troca_aulas": 375,
        "proxima_faixa": "Faixa Preta",
        "dias_minimos_ibjjf": 365,
        "texto_ibjjf": "1 ano (365 dias) mínimo na Faixa Marrom"
    }
}

def calcular_status_graduacao(faixa: str, grau_atual: int, aulas_desde_grad: int, data_ult_grad: date):
    hoje = date.today()
    dias_na_faixa = max((hoje - data_ult_grad).days, 0)

    if faixa not in REGRAS_GRADUACAO:
        return {
            "proxima_meta_nome": "Faixa Preta (Docência)",
            "aulas_no_ciclo": aulas_desde_grad,
            "aulas_meta_proxima": aulas_desde_grad,
            "faltam_proxima": 0,
            "progresso_proxima": 1.0,
            "aulas_acumuladas_faixa": aulas_desde_grad,
            "proxima_faixa": "Faixa Preta",
            "troca_aulas": aulas_desde_grad,
            "faltam_faixa": 0,
            "progresso_faixa": 1.0,
            "dias_na_faixa": dias_na_faixa,
            "dias_minimos_ibjjf": 0,
            "faltam_dias_ibjjf": 0,
            "progresso_tempo": 1.0,
            "texto_ibjjf": "Graduação máxima docente",
            "situacao_resumo": "✅ Graduado"
        }

    regra = REGRAS_GRADUACAO[faixa]
    grau_int = min(max(int(grau_atual), 0), 4)
    passo_degrau = regra["aulas_por_degrau"]

    if grau_int < 4:
        prox_grau = grau_int + 1
        nome_prox = f"{prox_grau}º Grau ({faixa})"
    else:
        nome_prox = f"Troca para {regra['proxima_faixa']}"

    faltam_prox = max(passo_degrau - aulas_desde_grad, 0)
    prog_prox = min(aulas_desde_grad / passo_degrau, 1.0) if passo_degrau > 0 else 1.0

    aulas_acumuladas_faixa = (grau_int * passo_degrau) + aulas_desde_grad
    meta_faixa = regra["troca_aulas"]
    faltam_faixa = max(meta_faixa - aulas_acumuladas_faixa, 0)
    prog_faixa = min(aulas_acumuladas_faixa / meta_faixa, 1.0) if meta_faixa > 0 else 1.0

    dias_min = regra["dias_minimos_ibjjf"]
    faltam_dias = max(dias_min - dias_na_faixa, 0)
    prog_tempo = min(dias_na_faixa / dias_min, 1.0) if dias_min > 0 else 1.0

    if faltam_faixa == 0 and faltam_dias == 0:
        situacao = f"🏆 APTO PARA {regra['proxima_faixa'].upper()}"
    elif faltam_faixa == 0 and faltam_dias > 0:
        situacao = f"⏳ Aulas OK (Faltam {faltam_dias}d IBJJF)"
    elif faltam_prox == 0 and grau_int < 4:
        situacao = f"⭐ APTO PARA {grau_int + 1}º GRAU"
    else:
        situacao = f"Faltam {faltam_prox} aulas p/ {nome_prox}"

    return {
        "proxima_meta_nome": nome_prox,
        "aulas_no_ciclo": aulas_desde_grad,
        "aulas_meta_proxima": passo_degrau,
        "faltam_proxima": faltam_prox,
        "progresso_proxima": prog_prox,
        "aulas_acumuladas_faixa": aulas_acumuladas_faixa,
        "proxima_faixa": regra["proxima_faixa"],
        "troca_aulas": meta_faixa,
        "faltam_faixa": faltam_faixa,
        "progresso_faixa": prog_faixa,
        "dias_na_faixa": dias_na_faixa,
        "dias_minimos_ibjjf": dias_min,
        "faltam_dias_ibjjf": faltam_dias,
        "progresso_tempo": prog_tempo,
        "texto_ibjjf": regra["texto_ibjjf"],
        "situacao_resumo": situacao
    }

def gerar_hash(senha: str) -> str:
    return hashlib.sha256(senha.encode("utf-8")).hexdigest()

def normalizar_num_policia(val: str) -> str:
    return "".join(filter(str.isdigit, str(val)))

# --- CONSULTAS AO BANCO DE DADOS ---
def carregar_membros():
    try:
        resp = supabase.table("membros").select("*").order("nome_completo").execute()
        return resp.data if resp else []
    except Exception as e:
        st.error(f"Erro ao carregar membros: {e}")
        return []

def carregar_aulas():
    try:
        resp = supabase.table("aulas").select("*").order("data_aula", desc=True).order("id", desc=True).execute()
        return resp.data if resp else []
    except Exception as e:
        st.error(f"Erro ao carregar aulas: {e}")
        return []

def carregar_presencas():
    try:
        resp = supabase.table("presencas").select("*").execute()
        return resp.data if resp else []
    except Exception as e:
        st.error(f"Erro ao carregar presenças: {e}")
        return []

def carregar_treinos_externos():
    try:
        resp = supabase.table("treinos_externos").select("*").order("data_treino", desc=True).order("id", desc=True).execute()
        return resp.data if resp else []
    except Exception:
        return []

def processar_estatisticas(membros, aulas, presencas, treinos_ext):
    if not membros:
        return pd.DataFrame(), pd.DataFrame(), 0

    df_membros = pd.DataFrame(membros)
    df_ativos = df_membros[df_membros["ativo"] == True].copy()

    if df_ativos.empty:
        return pd.DataFrame(), pd.DataFrame(), 0

    aulas_finalizadas = [a for a in aulas if a.get("status") == "FINALIZADA"]
    total_aulas_realizadas = len(aulas_finalizadas)
    mapa_aulas = {a["id"]: a for a in aulas_finalizadas}

    data_primeira_aula = (
        min(pd.to_datetime(a["data_aula"]).date() for a in aulas_finalizadas)
        if aulas_finalizadas else date.today()
    )

    def obter_data_ingresso(val):
        if pd.isna(val) or not val:
            return data_primeira_aula
        return pd.to_datetime(val).date()

    df_ativos["data_ingresso_dt"] = df_ativos.get("data_inicio", pd.Series([None] * len(df_ativos))).apply(obter_data_ingresso)

    def obter_data_grad(row):
        val = row.get("data_ultima_graduacao")
        if pd.isna(val) or not val:
            return row["data_ingresso_dt"]
        return pd.to_datetime(val).date()

    df_ativos["data_grad_dt"] = df_ativos.apply(obter_data_grad, axis=1)

    presencas_validas = [
        p for p in presencas
        if p.get("presenca_homologada") is True and p.get("aula_id") in mapa_aulas
    ]

    presencas_por_membro = {}
    for p in presencas_validas:
        mid = p.get("membro_id")
        aula_obj = mapa_aulas[p["aula_id"]]
        data_a = pd.to_datetime(aula_obj["data_aula"]).date()
        presencas_por_membro.setdefault(mid, []).append(data_a)

    externos_por_membro = {}
    for te in treinos_ext:
        if te.get("status") == "APROVADO":
            mid = te.get("membro_id")
            dt_t = pd.to_datetime(te["data_treino"]).date()
            externos_por_membro.setdefault(mid, []).append(dt_t)

    lista_presencas = []
    lista_elegiveis = []
    lista_pct_num = []
    lista_pct_str = []
    lista_externos_aprov = []
    lista_aulas_ciclo = []
    lista_aulas_faixa = []
    lista_status_grad = []

    for _, row in df_ativos.iterrows():
        mid = row["id"]
        dt_ing = row["data_ingresso_dt"]
        dt_grad = row["data_grad_dt"]
        saldo_ant_ciclo = int(row.get("aulas_anteriores_faixa") or 0)

        aulas_elegiveis = sum(
            1 for a in aulas_finalizadas
            if pd.to_datetime(a["data_aula"]).date() >= dt_ing
        )
        pres_membro = sum(
            1 for d_pres in presencas_por_membro.get(mid, [])
            if d_pres >= dt_ing
        )
        pres_desde_grad = sum(
            1 for d_pres in presencas_por_membro.get(mid, [])
            if d_pres >= dt_grad
        )
        ext_desde_grad = sum(
            1 for d_ext in externos_por_membro.get(mid, [])
            if d_ext >= dt_grad
        )

        aulas_no_ciclo = saldo_ant_ciclo + pres_desde_grad + ext_desde_grad
        info_g = calcular_status_graduacao(
            row.get("faixa", "Faixa Branca"),
            int(row.get("grau") or 0),
            aulas_no_ciclo,
            dt_grad
        )

        if aulas_elegiveis == 0:
            pct = 0.0
        else:
            pct = min((pres_membro / aulas_elegiveis) * 100.0, 100.0)

        lista_presencas.append(pres_membro)
        lista_elegiveis.append(aulas_elegiveis)
        lista_pct_num.append(pct)
        lista_pct_str.append(f"{pct:.1f}%".replace(".", ","))
        lista_externos_aprov.append(ext_desde_grad)
        lista_aulas_ciclo.append(aulas_no_ciclo)
        lista_aulas_faixa.append(info_g["aulas_acumuladas_faixa"])
        lista_status_grad.append(info_g["situacao_resumo"])

    df_ativos["Presenças"] = lista_presencas
    df_ativos["Aulas Elegíveis"] = lista_elegiveis
    df_ativos["pct_numerico"] = lista_pct_num
    df_ativos["% Assiduidade"] = lista_pct_str
    df_ativos["XP"] = df_ativos["Presenças"] * 100
    df_ativos["Ingresso"] = df_ativos["data_ingresso_dt"].apply(lambda d: d.strftime("%d/%m/%Y"))
    df_ativos["Treinos Ext."] = lista_externos_aprov
    df_ativos["Aulas no Grau"] = lista_aulas_ciclo
    df_ativos["Aulas na Faixa"] = lista_aulas_faixa
    df_ativos["Meta Graduação"] = lista_status_grad

    def definir_insignia(pct):
        if pct >= 90.0:
            return "🥇 Diamante (Elite Tatame)"
        elif pct >= 75.0:
            return "🥈 Ouro (Constância de Ferro)"
        elif pct >= 50.0:
            return "🥉 Prata (Evolução Contínua)"
        else:
            return "🥋 Bronze (Em Desenvolvimento)"

    df_ativos["Insígnia"] = df_ativos["pct_numerico"].apply(definir_insignia)

    faixas_docentes = ["ROXA", "MARROM", "PRETA", "VERMELHA"]
    df_ativos["Eh_Instrutor"] = df_ativos["faixa"].astype(str).str.upper().apply(
        lambda f: any(grad in f for grad in faixas_docentes)
    )

    df_alunos = df_ativos[~df_ativos["Eh_Instrutor"]].copy()
    df_alunos = df_alunos.sort_values(
        by=["pct_numerico", "Presenças", "nome_completo"],
        ascending=[False, False, True]
    ).reset_index(drop=True)
    df_alunos.index = df_alunos.index + 1

    df_instrutores = df_ativos[df_ativos["Eh_Instrutor"]].copy()

    def contar_aulas_ministradas(row):
        nome = str(row["nome_completo"]).upper()
        total = 0
        for a in aulas_finalizadas:
            if nome in str(a.get("instrutor", "")).upper():
                total += 1
        return total

    if not df_instrutores.empty:
        df_instrutores["Aulas Ministradas"] = df_instrutores.apply(contar_aulas_ministradas, axis=1)
        df_instrutores = df_instrutores.sort_values(by=["Aulas Ministradas", "nome_completo"], ascending=[False, True]).reset_index(drop=True)

    return df_alunos, df_instrutores, total_aulas_realizadas

# --- CONTROLE DE SESSÃO ---
if "autenticado" not in st.session_state:
    st.session_state["autenticado"] = False
    st.session_state["usuario_dados"] = None

def realizar_login(login_ou_np: str, senha_plana: str):
    login_limpo = login_ou_np.strip()
    np_limpo = normalizar_num_policia(login_limpo)
    senha_hash = gerar_hash(senha_plana.strip())

    try:
        query = supabase.table("membros").select("*").eq("ativo", True)
        if np_limpo:
            query = query.or_(f"login_usuario.eq.{login_limpo},numero_policia.ilike.%{np_limpo}%")
        else:
            query = query.eq("login_usuario", login_limpo)

        resp = query.execute()
        if resp and resp.data:
            user = resp.data[0]
            if user["senha_hash"] == senha_hash:
                st.session_state["autenticado"] = True
                st.session_state["usuario_dados"] = user
                return True, "Acesso autorizado."
            else:
                return False, "Senha incorreta."
        return False, "Militar não encontrado ou inativo."
    except Exception as e:
        return False, f"Erro de conexão: {e}"

def realizar_logout():
    st.session_state["autenticado"] = False
    st.session_state["usuario_dados"] = None

# =========================================================
# TELA 1: LOGIN
# =========================================================
if not st.session_state["autenticado"]:
    if os.path.exists(ARQUIVO_LOGO):
        col_img1, col_img2, col_img3 = st.columns([1.4, 1, 1.4])
        with col_img2:
            st.image(ARQUIVO_LOGO, use_container_width=True)

    st.markdown("<h2 style='text-align: center; color: #1f4e78;'>Programa Jiu-Jitsu Institucional (QCG / PMMG)</h2>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center; color: #555;'>Sistema Integrado de Instrução, Frequência e Graduação</p>", unsafe_allow_html=True)

    col_l1, col_l2, col_l3 = st.columns([1, 1.4, 1])
    with col_l2:
        with st.container(border=True):
            st.subheader("Entrar no Sistema")
            login_input = st.text_input("Nº de Polícia ou Login Cadastrado", placeholder="Ex: 1234567")
            senha_input = st.text_input("Senha", type="password")
            st.caption(f"💡 *Primeiro acesso? Utilize seu Nº de Polícia e a senha padrão `{SENHA_PADRAO_INICIAL}`.*")

            if st.button("Acessar Tatame", type="primary", use_container_width=True):
                if login_input and senha_input:
                    ok, msg = realizar_login(login_input, senha_input)
                    if ok:
                        st.rerun()
                    else:
                        st.error(msg)
                else:
                    st.warning("Informe usuário e senha.")

# =========================================================
# TELA 2: TROCA OBRIGATÓRIA NO PRIMEIRO ACESSO
# =========================================================
elif st.session_state["usuario_dados"].get("primeiro_acesso", False):
    u = st.session_state["usuario_dados"]
    st.markdown("<h2 style='text-align: center; color: #1f4e78;'>🔒 Atualização Obrigatória de Credenciais</h2>", unsafe_allow_html=True)
    st.markdown(
        f"<p style='text-align: center;'>Bem-vindo(a), <b>{u['posto_graduacao']} {u['nome_completo']}</b>. Defina seu novo login e sua senha pessoal para continuar.</p>",
        unsafe_allow_html=True
    )

    col_t1, col_t2, col_t3 = st.columns([1, 1.5, 1])
    with col_t2:
        with st.container(border=True):
            with st.form("form_troca_senha"):
                novo_login = st.text_input("Novo Nome de Usuário / Login", value=u["login_usuario"])
                nova_senha = st.text_input("Nova Senha Pessoal (mínimo 4 caracteres)", type="password")
                confirma_senha = st.text_input("Confirme a Nova Senha", type="password")

                if u.get("perfil") == "Administrador":
                    perfis = ["Administrador", "Instrutor", "Praticante"]
                    idx_p = perfis.index(u["perfil"]) if u["perfil"] in perfis else 0
                    novo_perfil = st.selectbox("Perfil de Acesso", perfis, index=idx_p)
                else:
                    novo_perfil = u.get("perfil", "Praticante")

                if st.form_submit_button("Salvar Credenciais e Entrar", type="primary", use_container_width=True):
                    if len(nova_senha) < 4:
                        st.error("A senha deve ter no mínimo 4 caracteres.")
                    elif nova_senha != confirma_senha:
                        st.error("As senhas não coincidem.")
                    elif not novo_login.strip():
                        st.error("O login não pode ficar em branco.")
                    else:
                        try:
                            novo_hash = gerar_hash(nova_senha)
                            supabase.table("membros").update({
                                "login_usuario": novo_login.strip().lower(),
                                "senha_hash": novo_hash,
                                "perfil": novo_perfil,
                                "primeiro_acesso": False
                            }).eq("id", u["id"]).execute()

                            st.session_state["usuario_dados"]["login_usuario"] = novo_login.strip().lower()
                            st.session_state["usuario_dados"]["senha_hash"] = novo_hash
                            st.session_state["usuario_dados"]["perfil"] = novo_perfil
                            st.session_state["usuario_dados"]["primeiro_acesso"] = False
                            st.success("Credenciais atualizadas!")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Erro ao atualizar (tente outro nome de login): {e}")

# =========================================================
# TELA 3: SISTEMA AUTENTICADO
# =========================================================
else:
    u = st.session_state["usuario_dados"]
    membros_lista = carregar_membros()
    aulas_lista = carregar_aulas()
    presencas_lista = carregar_presencas()
    treinos_ext_lista = carregar_treinos_externos()

    df_alunos, df_instrutores, total_aulas_realizadas = processar_estatisticas(
        membros_lista, aulas_lista, presencas_lista, treinos_ext_lista
    )

    mapa_membros = {m["id"]: m for m in membros_lista}
    pendentes_ext = [t for t in treinos_ext_lista if t.get("status") == "PENDENTE"]

    if os.path.exists(ARQUIVO_LOGO):
        st.sidebar.image(ARQUIVO_LOGO, use_container_width=True)

    st.sidebar.markdown(f"### 🥋 {u['posto_graduacao']} {u['nome_completo']}")
    st.sidebar.caption(f"Perfil: **{u['perfil']}** | {u.get('faixa', 'Faixa Branca')} ({u.get('grau', 0)}º grau)")

    with st.sidebar.expander("🔑 Alterar Minha Senha"):
        with st.form("form_alterar_senha_lateral"):
            pwd_atual = st.text_input("Senha Atual", type="password")
            pwd_nova = st.text_input("Nova Senha", type="password")
            if st.form_submit_button("Atualizar Senha"):
                if gerar_hash(pwd_atual) == u["senha_hash"]:
                    if len(pwd_nova) >= 4:
                        novo_h = gerar_hash(pwd_nova)
                        supabase.table("membros").update({"senha_hash": novo_h}).eq("id", u["id"]).execute()
                        st.session_state["usuario_dados"]["senha_hash"] = novo_h
                        st.success("Senha alterada!")
                    else:
                        st.error("Mínimo de 4 caracteres.")
                else:
                    st.error("Senha atual incorreta.")

    if st.sidebar.button("Sair (Logout)"):
        realizar_logout()
        st.rerun()

    st.sidebar.divider()

    opcoes = ["📅 Aulas & Check-in", "🏆 Ranking de Alunos", "👨‍🏫 Corpo de Instrutores", "👤 Área Individual"]
    if u["perfil"] in ["Administrador", "Instrutor"]:
        opcoes.append("👥 Gestão de Efetivo & Contas")
        opcoes.append("⚙️ Diário Completo (Admin)")

    if pendentes_ext and u["perfil"] in ["Administrador", "Instrutor"]:
        st.sidebar.warning(f"⏳ {len(pendentes_ext)} treino(s) externo(s) aguardando homologação!")

    menu = st.sidebar.radio("Navegação do Módulo", opcoes)

    # ---------------------------------------------------------
    # 1. MÓDULO: AULAS, CHECK-IN, RETROATIVO & HOMOLOGAÇÃO EXTERNA
    # ---------------------------------------------------------
    if menu == "📅 Aulas & Check-in":
        st.title("📅 Quadro de Instruções & Presença")
        st.caption("Agendamento de treinos, check-in antecipado, registro retroativo e homologação de treinos externos.")

        eh_gestor = u["perfil"] in ["Administrador", "Instrutor"]

        if eh_gestor:
            lista_instrutores_aptos = [
                f"{m['posto_graduacao']} {m['nome_completo']}"
                for m in sorted(
                    membros_lista,
                    key=lambda x: (0 if x.get("perfil") == "Instrutor" else 1, x.get("nome_completo", ""))
                )
                if m.get("ativo", True) and m.get("perfil") in ["Instrutor", "Administrador"]
            ]
            if not lista_instrutores_aptos:
                lista_instrutores_aptos = [f"{u['posto_graduacao']} {u['nome_completo']}"]

            if pendentes_ext:
                with st.expander(f"⏳ Solicitações de Treinos Externos Pendentes ({len(pendentes_ext)})", expanded=True):
                    st.caption("Treinos aprovados somam diretamente no contador de graduação do militar sem alterar o ranking de assiduidade do QCG.")
                    for item_ext in pendentes_ext:
                        m_sol = mapa_membros.get(item_ext["membro_id"], {})
                        nome_sol = f"{m_sol.get('posto_graduacao', '')} {m_sol.get('nome_completo', 'Militar')}"
                        dt_sol_fmt = pd.to_datetime(item_ext["data_treino"]).strftime("%d/%m/%Y")

                        c_info, c_ap, c_rec = st.columns([3, 0.8, 0.8])
                        c_info.markdown(
                            f"**{nome_sol}** — 📅 `{dt_sol_fmt}` | 📍 **{item_ext['academia_local']}**  \n"
                            f"*Obs:* {item_ext.get('observacao') or 'Sem observações'}"
                        )
                        if c_ap.button("✅ Aprovar", key=f"ap_ext_{item_ext['id']}", type="primary", use_container_width=True):
                            supabase.table("treinos_externos").update({
                                "status": "APROVADO",
                                "aprovado_por": f"{u['posto_graduacao']} {u['nome_completo']}"
                            }).eq("id", item_ext["id"]).execute()
                            st.success(f"Treino externo de {nome_sol} homologado!")
                            st.rerun()

                        if c_rec.button("❌ Recusar", key=f"rec_ext_{item_ext['id']}", use_container_width=True):
                            supabase.table("treinos_externos").update({
                                "status": "RECUSADO",
                                "aprovado_por": f"{u['posto_graduacao']} {u['nome_completo']}"
                            }).eq("id", item_ext["id"]).execute()
                            st.warning("Solicitação recusada.")
                            st.rerun()
                        st.divider()

            col_exp1, col_exp2 = st.columns(2)

            with col_exp1:
                with st.expander("➕ Agendar Nova Instrução (Treino Futuro)", expanded=False):
                    with st.form("form_criar_aula", clear_on_submit=True):
                        c1, c2 = st.columns(2)
                        data_aula = c1.date_input("Data do Treino", value=date.today())
                        horario_aula = c2.selectbox("Horário Padrão", HORARIOS_PADRAO, index=0)
                        horario_custom = st.text_input(
                            "Se escolheu 'Outro horário...', digite aqui:",
                            placeholder="Ex: 10h00 às 11h15 ou 19h30 às 20h45"
                        )

                        c3, c4 = st.columns(2)
                        local_aula = c3.text_input("Local", value="6º Andar - QCG")
                        instrutor_aula = c4.selectbox("Instrutor Responsável", lista_instrutores_aptos, index=0)

                        tema_aula = st.text_input("Tema / Técnicas Previstas", placeholder="Ex: Passagem de guarda emborcando e estabilização")

                        if st.form_submit_button("Publicar Aula Aberta", type="primary", use_container_width=True):
                            horario_final = horario_custom.strip() if horario_aula == "Outro horário..." else horario_aula

                            if horario_aula == "Outro horário..." and not horario_final:
                                st.error("Digite o horário personalizado da instrução.")
                            elif not tema_aula.strip():
                                st.error("Informe o tema da instrução.")
                            else:
                                supabase.table("aulas").insert({
                                    "data_aula": str(data_aula),
                                    "horario": horario_final,
                                    "local": local_aula,
                                    "instrutor": instrutor_aula,
                                    "tema": tema_aula.strip(),
                                    "status": "ABERTA"
                                }).execute()
                                st.success("Aula publicada para check-in!")
                                st.rerun()

            with col_exp2:
                with st.expander("⏪ Lançar Aula Retroativa (Histórico Anterior)", expanded=False):
                    with st.form("form_aula_retroativa", clear_on_submit=True):
                        st.caption("Registre instruções já realizadas em datas anteriores com chamada fechada.")
                        r1, r2 = st.columns(2)
                        data_retro = r1.date_input("Data da Aula Realizada", max_value=date.today())
                        horario_retro = r2.selectbox("Horário Realizado", HORARIOS_PADRAO, index=0, key="hor_retro")
                        horario_retro_custom = st.text_input(
                            "Se escolheu 'Outro horário...', digite aqui:",
                            placeholder="Ex: 10h00 às 11h15",
                            key="hor_retro_custom"
                        )

                        r3, r4 = st.columns(2)
                        local_retro = r3.text_input("Local", value="6º Andar - QCG", key="loc_retro")
                        inst_retro = r4.selectbox("Instrutor que Ministrou", lista_instrutores_aptos, index=0, key="inst_retro")

                        tema_retro = st.text_input("Tema / Técnicas Ministradas", placeholder="Ex: Fundamentos de fuga de quadril e americana")
                        interc_retro = st.text_input("Intercorrências", value="Sem intercorrências")

                        opcoes_presentes = {
                            m["id"]: f"{m['posto_graduacao']} {m['nome_completo']} ({m['faixa']})"
                            for m in membros_lista if m.get("ativo", True)
                        }
                        presentes_ids = st.multiselect(
                            "Selecione os Militares Presentes naquela Aula:",
                            options=list(opcoes_presentes.keys()),
                            format_func=lambda x: opcoes_presentes[x]
                        )

                        if st.form_submit_button("💾 Gravar Aula Retroativa e Homologar", type="primary", use_container_width=True):
                            horario_retro_final = horario_retro_custom.strip() if horario_retro == "Outro horário..." else horario_retro

                            if horario_retro == "Outro horário..." and not horario_retro_final:
                                st.error("Digite o horário personalizado da aula realizada.")
                            elif not tema_retro.strip():
                                st.error("Preencha o tema ministrado.")
                            elif not presentes_ids:
                                st.error("Selecione pelo menos um militar presente.")
                            else:
                                res_insert = supabase.table("aulas").insert({
                                    "data_aula": str(data_retro),
                                    "horario": horario_retro_final,
                                    "local": local_retro,
                                    "instrutor": inst_retro,
                                    "tema": tema_retro.strip(),
                                    "intercorrencias": interc_retro.strip(),
                                    "status": "FINALIZADA"
                                }).execute()

                                if res_insert and res_insert.data:
                                    nova_aula_id = res_insert.data[0]["id"]
                                    registros_presenca = [
                                        {
                                            "aula_id": nova_aula_id,
                                            "membro_id": mid,
                                            "checkin_confirmado": True,
                                            "presenca_homologada": True
                                        }
                                        for mid in presentes_ids
                                    ]
                                    supabase.table("presencas").insert(registros_presenca).execute()
                                    st.success(f"Aula de {data_retro.strftime('%d/%m/%Y')} registrada com {len(presentes_ids)} presença(s)!")
                                    st.rerun()

        st.divider()

        if not aulas_lista:
            st.info("Nenhuma instrução registrada até o momento.")
        else:
            for aula in aulas_lista[:15]:
                aula_id = aula["id"]
                status_aula = aula.get("status", "ABERTA")
                checkins_aula = [p for p in presencas_lista if p.get("aula_id") == aula_id]
                ids_confirmados = [p["membro_id"] for p in checkins_aula]
                qtd_homologados = sum(1 for p in checkins_aula if p.get("presenca_homologada"))

                cor_badge = "#0284c7" if status_aula == "ABERTA" else "#475569"
                texto_status = "ABERTA PARA CHECK-IN" if status_aula == "ABERTA" else f"FINALIZADA ({qtd_homologados} homologados)"

                with st.container():
                    st.markdown(
                        f"""
                        <div style='background-color: #f8fafc; border: 1px solid #cbd5e1; border-radius: 8px; padding: 14px; margin-bottom: 8px;'>
                            <span style='background-color: {cor_badge}; color: white; padding: 3px 8px; border-radius: 4px; font-weight: bold; font-size: 0.78rem;'>{texto_status}</span>
                            <span style='background-color: #0f172a; color: white; padding: 3px 8px; border-radius: 4px; font-weight: bold; font-size: 0.78rem; margin-left: 6px;'>⏰ {aula['horario']}</span>
                            <span style='background-color: #334155; color: white; padding: 3px 8px; border-radius: 4px; font-weight: bold; font-size: 0.78rem; margin-left: 6px;'>📍 {aula['local']}</span>
                            <h3 style='margin-top: 8px; margin-bottom: 2px; color: #0f172a;'>Data: {pd.to_datetime(aula['data_aula']).strftime('%d/%m/%Y')}</h3>
                            <p style='margin-bottom: 2px; color: #334155;'><b>Tema:</b> {aula['tema']}</p>
                            <p style='margin-bottom: 4px; color: #334155;'><b>Instrutor:</b> {aula['instrutor']}</p>
                            <p style='margin-bottom: 0px; color: #0369a1; font-weight: bold;'>👥 {len(checkins_aula)} militar(es) na lista de chamada</p>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )

                    c_acao, _ = st.columns([1.5, 2.5])
                    with c_acao:
                        if status_aula == "ABERTA":
                            if u["id"] not in ids_confirmados:
                                if st.button("🥋 Vou Treinar!", key=f"in_{aula_id}", type="primary", use_container_width=True):
                                    supabase.table("presencas").insert({
                                        "aula_id": aula_id,
                                        "membro_id": u["id"],
                                        "checkin_confirmado": True,
                                        "presenca_homologada": False
                                    }).execute()
                                    st.success("Check-in confirmado!")
                                    st.rerun()
                            else:
                                st.success("✅ Presença sinalizada!")
                                if st.button("Cancelar Presença", key=f"out_{aula_id}", use_container_width=True):
                                    supabase.table("presencas").delete().match({
                                        "aula_id": aula_id,
                                        "membro_id": u["id"]
                                    }).execute()
                                    st.info("Check-in cancelado.")
                                    st.rerun()

                    if eh_gestor:
                        with st.expander(f"📝 Homologar / Editar Chamada - Aula #{aula_id} ({pd.to_datetime(aula['data_aula']).strftime('%d/%m/%Y')})"):
                            disponiveis_add = {
                                m["id"]: f"{m['posto_graduacao']} {m['nome_completo']} ({m['faixa']})"
                                for m in membros_lista
                                if m.get("ativo", True) and m["id"] not in ids_confirmados
                            }
                            if disponiveis_add:
                                st.markdown("**➕ Incluir militar manualmente nesta chamada (novatos / sem check-in):**")
                                c_add1, c_add2 = st.columns([3, 1.2])
                                novos_ids = c_add1.multiselect(
                                    "Selecione quem deseja adicionar:",
                                    options=list(disponiveis_add.keys()),
                                    format_func=lambda x: disponiveis_add[x],
                                    key=f"add_sel_{aula_id}",
                                    label_visibility="collapsed",
                                    placeholder="Selecione um ou mais militares..."
                                )
                                if c_add2.button("➕ Adicionar e Homologar", key=f"btn_add_{aula_id}", use_container_width=True):
                                    if novos_ids:
                                        registros_novos = [
                                            {
                                                "aula_id": aula_id,
                                                "membro_id": mid,
                                                "checkin_confirmado": True,
                                                "presenca_homologada": True
                                            }
                                            for mid in novos_ids
                                        ]
                                        supabase.table("presencas").insert(registros_novos).execute()
                                        st.success(f"{len(novos_ids)} militar(es) incluído(s) e homologado(s)!")
                                        st.rerun()
                                    else:
                                        st.warning("Selecione ao menos um militar.")
                                st.divider()

                            if checkins_aula:
                                st.caption("Marque os militares que efetivamente compareceram:")
                                marcados = {}
                                for chk in checkins_aula:
                                    m_info = mapa_membros.get(chk["membro_id"], {})
                                    rotulo = f"{m_info.get('posto_graduacao', '')} {m_info.get('nome_completo', 'Militar')}"
                                    marcados[chk["id"]] = st.checkbox(
                                        rotulo,
                                        value=chk.get("presenca_homologada", False),
                                        key=f"hom_{aula_id}_{chk['id']}"
                                    )

                                b1, b2, b3 = st.columns(3)
                                if b1.button("💾 Salvar Frequência", key=f"sav_{aula_id}"):
                                    for pid, val in marcados.items():
                                        supabase.table("presencas").update({"presenca_homologada": val}).eq("id", pid).execute()
                                    st.success("Frequência salva!")
                                    st.rerun()

                                if status_aula == "ABERTA":
                                    if b2.button("🏁 Finalizar Aula", key=f"fin_{aula_id}"):
                                        for pid, val in marcados.items():
                                            supabase.table("presencas").update({"presenca_homologada": val}).eq("id", pid).execute()
                                        supabase.table("aulas").update({"status": "FINALIZADA"}).eq("id", aula_id).execute()
                                        st.success("Aula finalizada e computada no ranking!")
                                        st.rerun()

                                if b3.button("🗑️ Excluir Aula", key=f"del_{aula_id}"):
                                    supabase.table("aulas").delete().eq("id", aula_id).execute()
                                    st.warning("Aula excluída.")
                                    st.rerun()
                            else:
                                st.caption("Nenhum check-in registrado nesta aula ainda.")
                                if st.button("🗑️ Excluir Aula Vazia", key=f"del_vazia_{aula_id}"):
                                    supabase.table("aulas").delete().eq("id", aula_id).execute()
                                    st.rerun()

                    st.divider()

    # ---------------------------------------------------------
    # 2. RANKING DE ALUNOS (PROPORCIONAL À DATA DE INGRESSO)
    # ---------------------------------------------------------
    elif menu == "🏆 Ranking de Alunos":
        st.title("🏆 Ranking de Alunos & Praticantes")
        st.caption("Assiduidade calculada exclusivamente sobre as aulas do QCG a partir do ingresso; treinos externos aprovados somam na graduação.")

        if not df_alunos.empty:
            c1, c2, c3 = st.columns(3)
            c1.metric("Alunos Ativos", f"{len(df_alunos)}")
            c2.metric("Aulas Totais da Equipe", f"{total_aulas_realizadas}")

            lider_nome = df_alunos.iloc[0]["nome_completo"]
            lider_assid = df_alunos.iloc[0]["% Assiduidade"]
            lider_pres = df_alunos.iloc[0]["Presenças"]
            lider_eleg = df_alunos.iloc[0]["Aulas Elegíveis"]
            c3.metric("Líder de Assiduidade", f"{lider_assid} ({lider_pres}/{lider_eleg})", lider_nome)

            st.write("---")
            df_exibir = df_alunos[[
                "posto_graduacao", "nome_completo", "secao", "faixa", "grau",
                "Ingresso", "Presenças", "Aulas Elegíveis", "% Assiduidade", "Treinos Ext.", "Aulas no Grau", "Meta Graduação", "Insígnia"
            ]].rename(columns={
                "posto_graduacao": "Posto / Graduação",
                "nome_completo": "Nome Completo",
                "secao": "Seção",
                "faixa": "Faixa",
                "grau": "Grau"
            })
            st.dataframe(df_exibir, use_container_width=True)
        else:
            st.info("Cadastre os alunos na aba 'Gestão de Efetivo & Contas' para iniciar o ranking.")

    # ---------------------------------------------------------
    # 3. CORPO DE INSTRUTORES
    # ---------------------------------------------------------
    elif menu == "👨‍🏫 Corpo de Instrutores":
        st.title("👨‍🏫 Corpo de Instrutores & Graduados")
        st.caption("Controle de docência conforme Resolução nº 5.563/2026 (Faixa Roxa em diante).")

        if not df_instrutores.empty:
            for _, inst in df_instrutores.iterrows():
                with st.container():
                    c1, c2, c3 = st.columns([2, 1, 1])
                    c1.markdown(f"### {inst['posto_graduacao']} {inst['nome_completo']}")
                    c1.caption(f"Seção: {inst.get('secao', 'QCG')} | Graduação: **{inst['faixa']} ({inst['grau']}º grau)** | Ingresso: {inst['Ingresso']}")
                    c2.metric("Aulas Ministradas", f"{inst['Aulas Ministradas']} aulas")
                    c3.metric("Status", "Docência Ativa")
                    st.divider()
        else:
            st.info("Nenhum instrutor cadastrado (Faixa Roxa, Marrom ou Preta).")

    # ---------------------------------------------------------
    # 4. ÁREA INDIVIDUAL, CONTADOR IBJJF & TREINO EXTERNO
    # ---------------------------------------------------------
    elif menu == "👤 Área Individual":
        st.title("👤 Espelho Individual & Evolução de Graduação")

        df_todos = pd.concat([df_alunos, df_instrutores]).sort_values(by="nome_completo") if (not df_alunos.empty or not df_instrutores.empty) else pd.DataFrame()

        if not df_todos.empty:
            if u["perfil"] in ["Administrador", "Instrutor"]:
                nomes_lista = df_todos["nome_completo"].tolist()
                idx_padrao = nomes_lista.index(u["nome_completo"]) if u["nome_completo"] in nomes_lista else 0
                selecionado = st.selectbox("Selecione o Militar:", nomes_lista, index=idx_padrao)
                dados_m = df_todos[df_todos["nome_completo"] == selecionado].iloc[0]
            else:
                df_proprio = df_todos[df_todos["id"] == u["id"]]
                if not df_proprio.empty:
                    dados_m = df_proprio.iloc[0]
                else:
                    st.warning("Seus dados de desempenho ainda não estão disponíveis.")
                    st.stop()

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Graduação Atual", f"{dados_m['faixa']} ({dados_m['grau']}º grau)")

            if dados_m.get("Eh_Instrutor", False):
                c2.metric("Aulas Ministradas", f"{dados_m['Aulas Ministradas']} aulas")
                c3.metric("Data de Ingresso", dados_m["Ingresso"])
                c4.metric("Perfil", dados_m["perfil"])
            else:
                c2.metric("Presenças QCG / Elegíveis", f"{dados_m['Presenças']} / {dados_m['Aulas Elegíveis']}")
                c3.metric("Assiduidade QCG", f"{dados_m['% Assiduidade']}")
                c4.metric("Treinos Externos Aprov.", f"{dados_m['Treinos Ext.']} aulas", f"Ingresso: {dados_m['Ingresso']}")

            # --- PAINEL DE EVOLUÇÃO DE GRAUS E FAIXA (POR DEGRAU + IBJJF) ---
            st.write("---")
            st.subheader("🎯 Contador de Aulas & Carência IBJJF")

            info_grad = calcular_status_graduacao(
                dados_m["faixa"],
                int(dados_m.get("grau") or 0),
                int(dados_m["Aulas no Grau"]),
                dados_m["data_grad_dt"]
            )

            with st.container(border=True):
                g1, g2, g3 = st.columns(3)
                g1.metric(
                    "Aulas no Grau Atual (QCG + Ext.)",
                    f"{info_grad['aulas_no_ciclo']} aulas",
                    f"Contadas desde {dados_m['data_grad_dt'].strftime('%d/%m/%Y')}"
                )
                g2.metric(
                    f"Meta: {info_grad['proxima_meta_nome']}",
                    f"{info_grad['aulas_no_ciclo']} / {info_grad['aulas_meta_proxima']} aulas",
                    f"Faltam {info_grad['faltam_proxima']} aulas" if info_grad['faltam_proxima'] > 0 else "Meta atingida!"
                )
                g3.metric(
                    f"Acumulado p/ {info_grad['proxima_faixa']}",
                    f"{info_grad['aulas_acumuladas_faixa']} / {info_grad['troca_aulas']} aulas",
                    f"Faltam {info_grad['faltam_faixa']} aulas" if info_grad['faltam_faixa'] > 0 else "Aulas completas!"
                )

                st.markdown(f"**Progresso para {info_grad['proxima_meta_nome']} ({info_grad['aulas_meta_proxima']} aulas por degrau):**")
                st.progress(info_grad["progresso_proxima"])

                st.markdown(f"**Progresso Total na Faixa para {info_grad['proxima_faixa']} ({info_grad['troca_aulas']} aulas):**")
                st.progress(info_grad["progresso_faixa"])

                if info_grad["dias_minimos_ibjjf"] > 0:
                    status_dias_txt = (
                        "✅ Carência cumprida!"
                        if info_grad["faltam_dias_ibjjf"] == 0
                        else f"faltam {info_grad['faltam_dias_ibjjf']} dias"
                    )
                    st.markdown(
                        f"**Carência Mínima IBJJF ({info_grad['texto_ibjjf']}):** "
                        f"`{info_grad['dias_na_faixa']}` de `{info_grad['dias_minimos_ibjjf']}` dias cumpridos ({status_dias_txt})"
                    )
                    st.progress(info_grad["progresso_tempo"])
                else:
                    st.caption(f"ℹ️ **Regra IBJJF:** {info_grad['texto_ibjjf']} | Tempo registrado: `{info_grad['dias_na_faixa']} dias`.")

            # --- REGISTRO DE TREINO EM OUTRA ACADEMIA (APENAS PARA O PRÓPRIO PERFIL LOGADO) ---
            if dados_m["id"] == u["id"]:
                st.write("---")
                with st.expander("🥋 Registrar Treino em Outra Academia (Sujeito à Homologação)", expanded=False):
                    st.caption("Registre treinos realizados fora do QCG. Após aprovação do instrutor, o treino somará no seu contador de graduação.")
                    with st.form("form_treino_externo", clear_on_submit=True):
                        te1, te2 = st.columns([1, 2])
                        data_ext = te1.date_input("Data do Treino Externo", value=date.today(), max_value=date.today())
                        local_ext = te2.text_input("Academia / Local do Treino", placeholder="Ex: CT Tigers Extreme / Academia Gracie")
                        obs_ext = st.text_input("Tema / Observação (Opcional)", placeholder="Ex: Treino de guarda aberta e sparring")

                        if st.form_submit_button("📤 Enviar Treino para Homologação", type="primary"):
                            if not local_ext.strip():
                                st.error("Informe o nome da academia ou local onde treinou.")
                            else:
                                status_ini = "APROVADO" if u["perfil"] in ["Instrutor", "Administrador"] else "PENDENTE"
                                aprovador_ini = f"{u['posto_graduacao']} {u['nome_completo']}" if status_ini == "APROVADO" else None

                                supabase.table("treinos_externos").insert({
                                    "membro_id": u["id"],
                                    "data_treino": str(data_ext),
                                    "academia_local": local_ext.strip(),
                                    "observacao": obs_ext.strip(),
                                    "status": status_ini,
                                    "aprovado_por": aprovador_ini
                                }).execute()

                                if status_ini == "APROVADO":
                                    st.success("Treino externo registrado e computado na sua graduação!")
                                else:
                                    st.success("Solicitação enviada! Aguardando aprovação do instrutor.")
                                st.rerun()

            ext_membro = [t for t in treinos_ext_lista if t.get("membro_id") == dados_m["id"]]
            if ext_membro:
                st.subheader("🌐 Treinos em Outras Academias")
                df_ext_m = pd.DataFrame(ext_membro)
                df_ext_m["Data"] = pd.to_datetime(df_ext_m["data_treino"]).dt.strftime("%d/%m/%Y")
                st.dataframe(
                    df_ext_m[["Data", "academia_local", "observacao", "status", "aprovado_por"]].rename(columns={
                        "academia_local": "Academia / Local",
                        "observacao": "Observação",
                        "status": "Situação",
                        "aprovado_por": "Avaliado por"
                    }),
                    use_container_width=True
                )

            st.write("---")
            st.subheader("Histórico Detalhado de Instruções no QCG")

            dt_ingresso_m = dados_m["data_ingresso_dt"]
            ids_aulas_membro = {
                p["aula_id"] for p in presencas_lista
                if p.get("membro_id") == dados_m["id"] and p.get("presenca_homologada") is True
            }
            aulas_frequentadas = [
                a for a in aulas_lista
                if a["id"] in ids_aulas_membro and pd.to_datetime(a["data_aula"]).date() >= dt_ingresso_m
            ]

            if aulas_frequentadas:
                df_hist = pd.DataFrame(aulas_frequentadas)
                df_hist["Data"] = pd.to_datetime(df_hist["data_aula"]).dt.strftime("%d/%m/%Y")
                st.dataframe(
                    df_hist[["Data", "horario", "tema", "instrutor", "local", "status"]].rename(columns={
                        "horario": "Horário",
                        "tema": "Conteúdo Ministrado",
                        "instrutor": "Instrutor",
                        "local": "Local",
                        "status": "Situação"
                    }),
                    use_container_width=True
                )
            else:
                st.caption("Nenhuma presença homologada no QCG registrada a partir da data de ingresso.")
        else:
            st.info("Sem dados cadastrados.")

    # ---------------------------------------------------------
    # 5. GESTÃO DE EFETIVO, CONTAS & MONITORAMENTO DE GRADUAÇÃO
    # ---------------------------------------------------------
    elif menu == "👥 Gestão de Efetivo & Contas":
        st.title("👥 Gestão de Efetivo, Graduações e Acessos")
        st.caption(f"Cadastre novos praticantes ou instrutores e acompanhe a evolução de graus e faixas. Senha inicial padrão: `{SENHA_PADRAO_INICIAL}`.")

        with st.expander("➕ Cadastrar Novo Militar no Programa", expanded=False):
            with st.form("form_novo_membro", clear_on_submit=True):
                c1, c2, c3 = st.columns([1, 1, 2])
                posto_novo = c1.selectbox(
                    "Posto / Graduação",
                    ["Coronel", "Tenente-Coronel", "Major", "Capitão", "1º Tenente", "2º Tenente",
                     "Subtenente", "1º Sargento", "2º Sargento", "3º Sargento", "Cabo", "Soldado", "Servidor Civil"]
                )
                np_novo = c2.text_input("Nº de Polícia (ou MASp)", placeholder="Ex: 1234567")
                nome_novo = c3.text_input("Nome Completo", placeholder="Ex: JOÃO DA SILVA")

                c4, c5, c6, c7, c8 = st.columns([1.2, 1.1, 0.7, 1.1, 1.1])
                secao_novo = c4.text_input("Seção / Unidade", placeholder="Ex: DRH-2 / QCG")
                faixa_novo = c5.selectbox("Faixa Jiu-Jitsu", ["Faixa Branca", "Faixa Azul", "Faixa Roxa", "Faixa Marrom", "Faixa Preta"])
                grau_novo = c6.number_input("Grau", min_value=0, max_value=6, value=0)
                data_inicio_novo = c7.date_input("Data de Início na Equipe", value=date.today())

                if u["perfil"] == "Administrador":
                    perfil_novo = c8.selectbox("Perfil de Acesso", ["Praticante", "Instrutor", "Administrador"])
                else:
                    perfil_novo = "Praticante"
                    c8.text_input("Perfil de Acesso", value="Praticante", disabled=True)

                g_c1, g_c2 = st.columns(2)
                data_grad_novo = g_c1.date_input("Data da Última Graduação (Grau Atual)", value=date.today())
                aulas_ant_novo = g_c2.number_input("Aulas já feitas no grau atual antes do QCG", min_value=0, max_value=500, value=0)

                if st.form_submit_button("✅ Cadastrar Militar", type="primary"):
                    np_digitos = normalizar_num_policia(np_novo)
                    if not np_digitos or not nome_novo.strip():
                        st.error("Preencha o Nº de Polícia e o Nome Completo.")
                    else:
                        try:
                            supabase.table("membros").insert({
                                "numero_policia": np_novo.strip(),
                                "login_usuario": np_digitos,
                                "nome_completo": nome_novo.strip().upper(),
                                "posto_graduacao": posto_novo,
                                "secao": secao_novo.strip().upper(),
                                "faixa": faixa_novo,
                                "grau": int(grau_novo),
                                "data_inicio": str(data_inicio_novo),
                                "data_ultima_graduacao": str(data_grad_novo),
                                "aulas_anteriores_faixa": int(aulas_ant_novo),
                                "perfil": perfil_novo,
                                "ativo": True,
                                "senha_hash": gerar_hash(SENHA_PADRAO_INICIAL),
                                "primeiro_acesso": True
                            }).execute()
                            st.success(f"{posto_novo} {nome_novo.upper()} cadastrado com sucesso!")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Erro ao cadastrar (verifique se o Nº de Polícia já existe): {e}")

        st.write("---")
        st.subheader("📊 Painel de Acompanhamento de Graduação & Efetivo")

        if not df_alunos.empty:
            df_painel_grad = df_alunos[[
                "posto_graduacao", "nome_completo", "faixa", "grau",
                "Ingresso", "Treinos Ext.", "Aulas no Grau", "Aulas na Faixa", "Meta Graduação"
            ]].rename(columns={
                "posto_graduacao": "Posto/Grad",
                "nome_completo": "Nome Completo",
                "faixa": "Faixa",
                "grau": "Grau"
            })
            st.dataframe(df_painel_grad, use_container_width=True)

        if membros_lista:
            if u["perfil"] in ["Administrador", "Instrutor"]:
                st.subheader("Editar Graduação, Histórico no Grau, Data de Início ou Senha")
                e1, e2, e3, e4 = st.columns([2, 1.2, 0.8, 1.2])
                id_sel = e1.selectbox(
                    "Selecione o Militar:",
                    [m["id"] for m in membros_lista],
                    format_func=lambda x: f"{mapa_membros[x]['posto_graduacao']} {mapa_membros[x]['nome_completo']}"
                )
                alvo = mapa_membros[id_sel]

                faixas_list = ["Faixa Branca", "Faixa Azul", "Faixa Roxa", "Faixa Marrom", "Faixa Preta"]
                f_atual = e2.selectbox("Faixa", faixas_list, index=faixas_list.index(alvo["faixa"]) if alvo["faixa"] in faixas_list else 0)
                g_atual = e3.number_input("Grau", min_value=0, max_value=6, value=int(alvo.get("grau", 0)), key="ed_grau")

                perfis_list = ["Praticante", "Instrutor", "Administrador"]
                p_atual = e4.selectbox(
                    "Perfil",
                    perfis_list,
                    index=perfis_list.index(alvo["perfil"]) if alvo["perfil"] in perfis_list else 0,
                    disabled=(u["perfil"] != "Administrador")
                )

                d1, d2, d3 = st.columns(3)
                dt_alvo_raw = alvo.get("data_inicio")
                dt_alvo_val = pd.to_datetime(dt_alvo_raw).date() if dt_alvo_raw else date.today()
                dt_inicio_atual = d1.date_input("Data de Início na Equipe", value=dt_alvo_val, key="ed_dt_inicio")

                dt_grad_raw = alvo.get("data_ultima_graduacao")
                dt_grad_val = pd.to_datetime(dt_grad_raw).date() if dt_grad_raw else dt_alvo_val
                dt_grad_atual = d2.date_input("Data da Última Graduação", value=dt_grad_val, key="ed_dt_grad")

                aulas_ant_atual = d3.number_input(
                    "Aulas Anteriores no Grau Atual (Antes do QCG)",
                    min_value=0,
                    max_value=500,
                    value=int(alvo.get("aulas_anteriores_faixa") or 0),
                    key="ed_aulas_ant"
                )

                b_ed1, b_ed2 = st.columns(2)
                if b_ed1.button("💾 Atualizar Dados do Militar", use_container_width=True):
                    dados_upd = {
                        "faixa": f_atual,
                        "grau": int(g_atual),
                        "data_inicio": str(dt_inicio_atual),
                        "data_ultima_graduacao": str(dt_grad_atual),
                        "aulas_anteriores_faixa": int(aulas_ant_atual)
                    }
                    if u["perfil"] == "Administrador":
                        dados_upd["perfil"] = p_atual
                    supabase.table("membros").update(dados_upd).eq("id", id_sel).execute()
                    st.success("Cadastro e contador de graduação atualizados!")
                    st.rerun()

                if u["perfil"] == "Administrador":
                    if b_ed2.button(f"🔄 Resetar Senha para '{SENHA_PADRAO_INICIAL}'", use_container_width=True):
                        supabase.table("membros").update({
                            "senha_hash": gerar_hash(SENHA_PADRAO_INICIAL),
                            "primeiro_acesso": True
                        }).eq("id", id_sel).execute()
                        st.warning("Senha resetada! O militar deverá criar nova senha no próximo login.")
                        st.rerun()

    # ---------------------------------------------------------
    # 6. DIÁRIO COMPLETO (ADMIN)
    # ---------------------------------------------------------
    elif menu == "⚙️ Diário Completo (Admin)":
        st.title("⚙️ Diário Técnico Consolidado")
        if aulas_lista:
            df_aulas_view = pd.DataFrame(aulas_lista)
            st.dataframe(df_aulas_view, use_container_width=True)
        else:
            st.info("Nenhuma aula registrada no banco.")
