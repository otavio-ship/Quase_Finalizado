import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import Header from "../components/Header.jsx";
import Footer from "../components/Footer.jsx";
import styles from "../styles/AdmCardapio.module.css";

function AdmCardapio() {
    const [lanches, setLanches] = useState([]);
    const [loading, setLoading] = useState(true);
    const navigate = useNavigate();

    useEffect(() => {
        const tipo = localStorage.getItem("tipo");
        if (tipo === "garcom") {
            navigate("/erro");
            return;
        }
        fetch("http://localhost:5000/listar_lanches")
            .then(res => res.json())
            .then(data => setLanches(data))
            .finally(() => setLoading(false));
    }, []);

    async function excluirLanche(id) {
        await fetch(`http://localhost:5000/excluir_lanche/${id}`, { method: "DELETE" });
        setLanches(lanches.filter(l => l.id !== id));
    }

    return (
        <div className={styles.container}>
            <Header />

            <div className={styles.main}>
                <aside className={styles.sidebar}>
                    <nav className={styles.sidebarNav}>
                        <span className={styles.sidebarLink} onClick={() => navigate("/dashboard-usuario")}>Usuários</span>
                        <span className={`${styles.sidebarLink} ${styles.active}`}>Produtos</span>
                        <span className={styles.sidebarLink} onClick={() => navigate("/AdminMesas")}>Mesas</span>
                    </nav>

                    <div className={styles.sidebarBottom}>
                        <button className={styles.logoutBtn} onClick={() => {
                            localStorage.removeItem("token");
                            navigate("/");
                        }}>
                            ⎋
                        </button>
                    </div>
                </aside>

                <main className={styles.content}>
                    <h2 className={styles.sectionTitle}>Produtos</h2>

                    <div className={styles.lanchesContainer}>
                        {loading ? (
                            <p>Carregando...</p>
                        ) : (
                            lanches.map(l => (
                                <div key={l.id} className={styles.lancheCard}>
                                    <img
                                        src={`http://localhost:5000/static/uploads/lanches/lanche_${l.id}.png`}
                                        alt={l.nome}
                                        onError={(e) => { e.target.src = ""; }}
                                    />
                                    <h3>{l.nome}</h3>
                                    <p className={styles.price}>R$ {l.preco}</p>
                                    <p className={styles.descricao}>{l.descricao}</p>
                                    <div className={styles.actions}>
                                        <button className={styles.editBtn} onClick={() => navigate(`/EditarLanche/${l.id}`)}>Editar</button>
                                        <button className={styles.deleteBtn} onClick={() => excluirLanche(l.id)}>Excluir</button>
                                    </div>
                                </div>
                            ))
                        )}
                    </div>

                    <button className={styles.addBtn} onClick={() => navigate("/AdicionarLanche")}>
                        +
                    </button>
                </main>
            </div>

            <Footer />
        </div>
    );
}

export default AdmCardapio;