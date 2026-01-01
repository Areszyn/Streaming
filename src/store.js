const store = new Map();
const TTL = 24 * 60 * 60 * 1000; // 24 hours

// Periodically clean up expired tokens
const cleanupInterval = setInterval(() => {
    const now = Date.now();
    for (const [token, data] of store.entries()) {
        if (now - data.createdAt > TTL) {
            store.delete(token);
        }
    }
}, 60 * 60 * 1000); // Check every hour

module.exports = {
    stopCleanup: () => clearInterval(cleanupInterval),
    set: (token, data) => {
        store.set(token, { ...data, createdAt: Date.now() });
    },
    get: (token) => {
        const data = store.get(token);
        if (!data) return null;
        // Check expiration on access as well
        if (Date.now() - data.createdAt > TTL) {
            store.delete(token);
            return null;
        }
        return data;
    },
    delete: (token) => store.delete(token),
    // For testing
    _store: store
};
