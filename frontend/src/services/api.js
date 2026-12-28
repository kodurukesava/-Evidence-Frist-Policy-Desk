
import axios from "axios";

const api = axios.create({
    baseURL: "http://127.0.0.1:8001",
    headers: {
        "Content-Type": "application/json",
    },
});

// Automatically attach the logged-in user's JWT token.
api.interceptors.request.use(
    (config) => {
        try {
            const savedSession = sessionStorage.getItem("auth_session");

            if (savedSession) {
                const session = JSON.parse(savedSession);

                if (session.accessToken) {
                    config.headers.Authorization =
                        `Bearer ${session.accessToken}`;
                }
            }

            // Let Axios set the multipart boundary for file uploads.
            if (config.data instanceof FormData) {
                delete config.headers["Content-Type"];
            }
        } catch (error) {
            console.error("Authentication interceptor error:", error);
        }

        return config;
    },
    (error) => Promise.reject(error)
);

export default api;
