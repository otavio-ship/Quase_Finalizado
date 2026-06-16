import { useCallback, useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import Header from "../components/Header.jsx";
import Footer from "../components/Footer.jsx";
import styles from "../styles/EditarMesa.module.css";

function EditarMesa() {
    const { id } = useParams();
    const navigate = useNavigate();
    const API_BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:5000";

    const [nome, setNome] = useState("");
    const [status, setStatus] = useState("livre");
    const [pedidos, setPedidos] = useState([]);
    const [loading, setLoading] = useState(true);
    const [loadingPedidos, setLoadingPedidos] = useState(false);
    const [saving, setSaving] = useState(false);
    const [error, setError] = useState("");
    const [success, setSuccess] = useState("");

    const carregarMesa = useCallback(async () => {
        setLoading(true);
        setError("");
        setSuccess("");

        try {
            const response = await fetch(`${API_BASE_URL}/mesas/${id}`);

            if (!response.ok) {
                throw new Error("Mesa não encontrada");
            }

            const data = await response.json();
            const mesa = data.mesa || data;

            if (mesa.erro) {
                throw new Error(mesa.erro);
            }

            const mesaStatus = mesa.status || (mesa.ocupada ? "ocupada" : "livre");
            setNome(mesa.nome || `Mesa ${mesa.id || id}`);
            setStatus(mesaStatus === "ocupada" ? "ocupada" : "livre");
            setPedidos(normalizarPedidos(mesa.pedidos || mesa.orders || []));
        } catch {
            setError("Não foi possível carregar a mesa. Verifique a conexão com o servidor.");
        } finally {
            setLoading(false);
        }
    }, [id, API_BASE_URL]);

    useEffect(() => {
        if (!id) {
            navigate("/AdminMesas");
            return;
        }

        const tipo = localStorage.getItem("tipo");
        if (tipo === "garcom") {
            navigate("/erro");
            return;
        }

        const timeout = setTimeout(() => {
            carregarMesa();
        }, 0);

        return () => clearTimeout(timeout);
    }, [id, navigate, carregarMesa]);

    useEffect(() => {
        if (!id) {
            return;
        }

        let ignore = false;

        async function carregarPedidos() {
            setLoadingPedidos(true);

            try {
                const response = await fetch(`${API_BASE_URL}/mesas/${id}/pedidos`);

                if (!response.ok) {
                    throw new Error("Pedidos não encontrados");
                }

                const data = await response.json();

                if (!ignore) {
                    setPedidos(normalizarPedidos(data));
                }
            } catch {
                if (!ignore) {
                    setLoadingPedidos(false);
                }
            } finally {
                if (!ignore) {
                    setLoadingPedidos(false);
                }
            }
        }

        carregarPedidos();

        return () => {
            ignore = true;
        };
    }, [id, API_BASE_URL]);

    async function handleSubmit(e) {
        e.preventDefault();
        setError("");
        setSuccess("");

        const nomeTrim = nome.trim();

        if (!nomeTrim) {
            setError("Informe o nome da mesa.");
            return;
        }

        setSaving(true);

        try {
            const response = await fetch(`${API_BASE_URL}/mesas/${id}`, {
                method: "PUT",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    nome: nomeTrim,
                    status
                })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.erro || data.error || "Erro ao atualizar mesa.");
            }

            setSuccess("Mesa atualizada com sucesso!");
        } catch (err) {
            setError(err.message || "Erro de conexão com o servidor.");
        } finally {
            setSaving(false);
        }
    }

    function formatarItens(pedido) {
        if (!pedido.itens || pedido.itens.length === 0) {
            return "Sem itens cadastrados";
        }

        return pedido.itens.map((item) => {
            const nome = item.nome || item.produto_nome || item.lanche_nome || item.descricao || "Item";
            const quantidade = item.quantidade || item.qtd || item.qtde || 1;
            const valor = item.preco || item.valor || item.preco_unitario || 0;
            const valorFormatado = valor ? ` - ${formatarMoeda(valor)}` : "";

            return `${quantidade}x ${nome}${valorFormatado}`;
        }).join(" / ");
    }

    return (
        <div className={styles.container}>
            <Header />

            <div className={styles.main}>
                <aside className={styles.sidebar}>
                    <nav className={styles.sidebarNav}>
                        <span className={styles.sidebarLink} onClick={() => navigate("/dashboard-usuario")}>Usuários</span>
                        <span className={styles.sidebarLink} onClick={() => navigate("/AdmCardapio")}>Produtos</span>
                        <span className={`${styles.sidebarLink} ${styles.active}`}>Mesas</span>
                    </nav>

                    <div className={styles.sidebarBottom}>
                        <button className={styles.logoutBtn} onClick={() => {
                            localStorage.removeItem("token");
                            navigate("/");
                        }}>
                            Sair
                        </button>
                    </div>
                </aside>

                <main className={styles.content}>
                    <h2 className={styles.sectionTitle}>Editar Mesa</h2>

                    {error && <p className={styles.error}>{error}</p>}
                    {success && <p className={styles.success}>{success}</p>}

                    {loading ? (
                        <p>Carregando...</p>
                    ) : (
                        <div className={styles.editLayout}>
                            <section className={styles.formCard}>
                                <h3>Dados da mesa</h3>

                                <form onSubmit={handleSubmit} className={styles.form}>
                                    <div className={styles.inputGroup}>
                                        <label htmlFor="nomeMesa">Nome da mesa:</label>
                                        <input
                                            id="nomeMesa"
                                            type="text"
                                            value={nome}
                                            onChange={(e) => setNome(e.target.value)}
                                            placeholder="Digite o nome da mesa"
                                            required
                                        />
                                    </div>

                                    <div className={styles.inputGroup}>
                                        <label htmlFor="statusMesa">Status:</label>
                                        <select id="statusMesa" value={status} onChange={(e) => setStatus(e.target.value)}>
                                            <option value="livre">Livre</option>
                                            <option value="ocupada">Ocupada</option>
                                        </select>
                                    </div>

                                    <button type="submit" disabled={saving} className={styles.saveBtn}>
                                        {saving ? "Salvando..." : "Salvar alterações"}
                                    </button>

                                    <button type="button" className={styles.backBtn} onClick={() => navigate("/AdminMesas")}>
                                        Voltar para mesas
                                    </button>
                                </form>
                            </section>

                            <section className={styles.pedidosCard}>
                                <div className={styles.pedidosHeader}>
                                    <div>
                                        <h3>Pedidos da mesa</h3>
                                        <p>Visualize os pedidos vinculados a esta mesa.</p>
                                    </div>
                                    <span className={`${styles.statusBadge} ${status === "ocupada" ? styles.ocupada : styles.livre}`}>
                                        {status === "ocupada" ? "Ocupada" : "Livre"}
                                    </span>
                                </div>

                                {loadingPedidos ? (
                                    <p>Carregando pedidos...</p>
                                ) : pedidos.length === 0 ? (
                                    <p className={styles.empty}>Nenhum pedido aberto nesta mesa.</p>
                                ) : (
                                    <div className={styles.pedidosList}>
                                        {pedidos.map((pedido) => (
                                            <article key={pedido.id} className={styles.pedidoCard}>
                                                <div className={styles.pedidoTop}>
                                                    <strong>{pedido.numero}</strong>
                                                    <span>{pedido.status}</span>
                                                </div>

                                                <p className={styles.itens}>{formatarItens(pedido)}</p>

                                                <div className={styles.pedidoFooter}>
                                                    <span>{pedido.criado_em ? `Criado em: ${pedido.criado_em}` : "Sem data de criação"}</span>
                                                    <strong>{formatarMoeda(pedido.total)}</strong>
                                                </div>
                                            </article>
                                        ))}
                                    </div>
                                )}
                            </section>
                        </div>
                    )}
                </main>
            </div>

            <Footer />
        </div>
    );
}

function normalizarPedidos(data) {
    const lista = Array.isArray(data)
        ? data
        : Array.isArray(data?.pedidos)
            ? data.pedidos
            : Array.isArray(data?.orders)
                ? data.orders
                : [];

    return lista.map((pedido, index) => {
        const itens = Array.isArray(pedido.itens)
            ? pedido.itens
            : Array.isArray(pedido.produtos)
                ? pedido.produtos
                : Array.isArray(pedido.lanches)
                    ? pedido.lanches
                    : [];

        return {
            id: pedido.id || pedido.pedido_id || index + 1,
            numero: pedido.numero || pedido.numero_pedido || pedido.id || `Pedido ${index + 1}`,
            status: pedido.status || "Aberto",
            total: pedido.total ?? pedido.valor_total ?? pedido.preco_total ?? 0,
            criado_em: pedido.criado_em || pedido.data || pedido.data_criacao || "",
            itens
        };
    });
}

function formatarMoeda(valor) {
    const numero = Number(valor);

    if (Number.isNaN(numero)) {
        return "";
    }

    return numero.toLocaleString("pt-BR", {
        style: "currency",
        currency: "BRL"
    });
}

export default EditarMesa;
