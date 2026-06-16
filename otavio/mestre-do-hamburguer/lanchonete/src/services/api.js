const API_BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:5000";

const apiService = {
    async login(email, senha) {
        const response = await fetch(`${API_BASE_URL}/login_usuario`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ email, senha })
        });
        return await response.json();
    },

    async forgotPassword(email) {
        const response = await fetch(`${API_BASE_URL}/esqueceu_senha`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ email })
        });
        const data = await response.json();
        return { ok: response.ok, ...data };
    },

    async verifyCode(codigo, email) {
        try {
            const response = await fetch(`${API_BASE_URL}/verificar_codigo`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({ codigo, email })
            });
            return await response.json();
        } catch (err) {
            return { success: false, erro: 'Erro ao conectar com o servidor' };
        }
    },

    async resetPassword(email, codigo, novaSenha, confirmarSenha) {
        const response = await fetch(`${API_BASE_URL}/redefinir_senha`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ email, codigo, nova_senha: novaSenha, confirmar_senha: confirmarSenha })
        });
        return await response.json();
    },

    async getLanches() {
        const response = await fetch(`${API_BASE_URL}/listar_lanches`);
        return await response.json();
    },

    async getLanche(id) {
        const response = await fetch(`${API_BASE_URL}/lanche/${id}`);
        return await response.json();
    },

    async createLanche(formData) {
        const response = await fetch(`${API_BASE_URL}/criar_lanche`, {
            method: "POST",
            body: formData
        });
        return await response.json();
    },

    async updateLanche(id, data) {
        const response = await fetch(`${API_BASE_URL}/editar_lanche/${id}`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(data)
        });
        return await response.json();
    },

    async deleteLanche(id) {
        const response = await fetch(`${API_BASE_URL}/excluir_lanche/${id}`, {
            method: "DELETE"
        });
        return await response.json();
    }
};

export default apiService;