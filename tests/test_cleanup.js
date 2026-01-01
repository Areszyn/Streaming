const store = require('../src/store');

const testCleanup = () => {
    console.log('--- Testing Store Cleanup ---');

    // 1. Set a token
    const token1 = 'token_active';
    store.set(token1, { fileId: '123' });
    console.log(`Set token: ${token1}`);

    // 2. Verify it exists
    if (store.get(token1)) {
        console.log('Token exists (Correct)');
    } else {
        console.error('Token should exist!');
    }

    // 3. Simulate Expiration (Hack internal store for test)
    // We cannot easily mock Date.now() for the module without proxyquire
    // So we will manually modify the createdAt in the internal map if possible
    // The exported 'store' has a '_store' property I added for testing.

    const internalMap = store._store;
    const data = internalMap.get(token1);
    data.createdAt = Date.now() - (25 * 60 * 60 * 1000); // 25 hours ago
    internalMap.set(token1, data);
    console.log('Modified token timestamp to be expired.');

    // 4. Verify it returns null on get
    const res = store.get(token1);
    if (res === null) {
        console.log('Token returned null on access (Correctly expired)');
    } else {
        console.error('Token should have expired!');
    }

    // 5. Verify manual delete
    store.set('token_delete', { fileId: '456' });
    store.delete('token_delete');
    if (!store.get('token_delete')) {
        console.log('Token deleted manually (Correct)');
    }

    // Stop interval to allow script to exit
    if (store.stopCleanup) store.stopCleanup();

    console.log('--- Cleanup Test Finished ---');
};

testCleanup();
