import { BrowserRouter, Routes, Route } from "react-router-dom";
import Login from "./assets/pages/Login.jsx";
import EsqueciSenha from "./assets/pages/EsqueciSenha.jsx";
import Codigo from "./assets/pages/Codigo.jsx";
import RedefinirSenha from "./assets/pages/RedefinirSenha.jsx";
import DashboardUsuario from "./assets/pages/DashboardUsuario.jsx";
import CadastroUsuario from "./assets/pages/CadastroUsuario.jsx";
import CadastroMesa from "./assets/pages/CadastroMesa.jsx";
import ConfirmarCodigo from "./assets/pages/ConfirmarCodigo.jsx";
import AdmCardapio from "./assets/pages/AdmCardapio";
import AdicionarLanche from "./assets/pages/AdicionarLanche.jsx";
import EditarLanche from "./assets/pages/EditarLanche.jsx";
import EditarUsuario from "./assets/pages/EditarUsuario.jsx";
import EditarMesa from "./assets/pages/EditarMesa.jsx";
import Pagina404 from "./assets/pages/Pagina404.jsx";
import AdminMesas from "./assets/pages/AdminMesas.jsx";
import "./App.css";

function App() {
    return (
        <BrowserRouter>
            <Routes>
                <Route path="/" element={<Login />} />
                <Route path="/EsqueciSenha" element={<EsqueciSenha />} />
                <Route path="/Codigo" element={<Codigo />} />
                <Route path="/RedefinirSenha" element={<RedefinirSenha />} />
                <Route
                    path="/dashboard-usuario"
                    element={
                        localStorage.getItem("token")
                            ? <DashboardUsuario />
                            : <Login />
                    }
                />
                <Route
                    path="/CadastroUsuario"
                    element={
                        localStorage.getItem("token")
                            ? <CadastroUsuario />
                            : <Login />
                    }
                />

                <Route
                    path="/AdmCardapio"
                    element={
                        localStorage.getItem("token")
                            ? <AdmCardapio />
                            : <Login />
                    }
                />

                <Route
                    path="/CadastroMesa"
                    element={
                        localStorage.getItem("token")
                            ? <CadastroMesa />
                            : <Login />
                    }
                />

                <Route
                    path="/AdminMesas"
                    element={
                        localStorage.getItem("token")
                            ? <AdminMesas />
                            : <Login />
                    }
                />
                <Route path="/EditarUsuario/:id" element={<EditarUsuario />} />
                <Route path="/confirmar-codigo" element={<ConfirmarCodigo />} />
                <Route path="/AdmCardapio" element={<AdmCardapio />} />
                <Route path="/AdicionarLanche" element={<AdicionarLanche />} />
                <Route path="/CadastroMesa" element={<CadastroMesa />} />
                <Route path="/EditarLanche/:id" element={<EditarLanche />} />
                <Route path="/EditarMesa/:id" element={<EditarMesa />} />
                <Route path="/AdminMesas" element={<AdminMesas />} />
                <Route path="/erro" element={<Pagina404 />} />
                <Route path="*" element={<Pagina404 />} />
            </Routes>
        </BrowserRouter>
    );
}

export default App;
