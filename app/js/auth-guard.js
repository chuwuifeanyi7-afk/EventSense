async function validateToken() {
    const token = localStorage.getItem('access_token');
    if (!token) {
        window.location.href = 'Sign-in.html';
        return;
    }
    try {
        const payload = JSON.parse(atob(token.split('.')[1]));
        const now = Math.floor(Date.now() / 1000);
        if (payload.exp && payload.exp < now) {
            localStorage.removeItem('access_token');
            localStorage.removeItem('role');
            window.location.href = 'Sign-in.html';
            return;
        }
    } catch {
        localStorage.removeItem('access_token');
        localStorage.removeItem('role');
        window.location.href = 'Sign-in.html';
    }
}

validateToken();
