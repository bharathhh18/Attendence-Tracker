const API_URL = "https://attendence-tracker-ct4j.onrender.com";

const loginSection = document.getElementById("loginSection");
const registerSection = document.getElementById("registerSection");


// SWITCH TO REGISTER
document.getElementById("showRegister").addEventListener("click", (e) => {
    e.preventDefault();

    loginSection.classList.add("hidden");
    registerSection.classList.remove("hidden");
});


// SWITCH TO LOGIN
document.getElementById("showLogin").addEventListener("click", (e) => {
    e.preventDefault();

    registerSection.classList.add("hidden");
    loginSection.classList.remove("hidden");
});


// LOGIN
document.getElementById("loginForm").addEventListener("submit", async (e) => {

    e.preventDefault();

    const email = document.getElementById("loginEmail").value.trim();

    const password = document.getElementById("loginPassword").value;

    const error = document.getElementById("loginError");

    error.textContent = "";

    try {

        const response = await fetch(`${API_URL}/login`, {
            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                email,
                password
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Login failed");
        }

        // STORE JWT
        localStorage.setItem("access_token", data.access_token);

        // STORE USER NAME
        localStorage.setItem("user_name", data.user.name);

        // OPEN DASHBOARD
        window.location.href = "tracker.html";

    } catch (err) {

        error.textContent = err.message;

    }

});


// REGISTER
document.getElementById("registerForm").addEventListener("submit", async (e) => {

    e.preventDefault();

    const name = document.getElementById("registerName").value.trim();

    const email = document.getElementById("registerEmail").value.trim();

    const password = document.getElementById("registerPassword").value;

    const confirmPassword = document.getElementById("confirmPassword").value;

    const error = document.getElementById("registerError");

    error.textContent = "";

    if (password !== confirmPassword) {
        error.textContent = "Passwords do not match";
        return;
    }

    try {

        const response = await fetch(`${API_URL}/register`, {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify({
                name,
                email,
                password
            })

        });

        const text = await response.text();

        let data = {};

        try {
                data = text ? JSON.parse(text) : {};
            }
        catch {
                data = {};
            }

        if (!response.ok) {
            throw new Error(
            data.detail || "Login failed. Please try again."
            );
        }

        if (!response.ok) {
            throw new Error(data.detail || "Registration failed");
        }

        alert("Registration successful! Please login.");

        document.getElementById("registerForm").reset();

        registerSection.classList.add("hidden");
        loginSection.classList.remove("hidden");

    } catch (err) {

        error.textContent = err.message;

    }

});