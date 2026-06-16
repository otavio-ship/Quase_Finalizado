import { useNavigate } from "react-router-dom";
import Header from "../components/Header.jsx";
import Footer from "../components/Footer.jsx";
import styles from "../styles/Pagina404.module.css";

function Pagina404() {
    const navigate = useNavigate();

    return (
        <div className={styles.pageContainer}>
            <Header />

            <main className={styles.content}>
                <div className={styles.card}>
                    <div className={styles.emoji}>😕</div>
                    <h1>Erro 404</h1>
                    <p>Página não encontrada.</p>
                    <button className={styles.button} onClick={() => navigate("/")}>
                        Voltar para o início
                    </button>
                </div>
            </main>

            <Footer />
        </div>
    );
}

export default Pagina404;
