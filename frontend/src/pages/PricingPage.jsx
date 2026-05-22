import React from 'react';
import Navbar from '../components/Navbar';
import Pricing from '../components/Pricing';

const PricingPage = () => {
    const isAuthenticated = Boolean(localStorage.getItem('authToken'));

    return (
        <div className="min-h-screen bg-[var(--bg-primary)]">
            {isAuthenticated ? <Navbar /> : null}
            <main className="page-transition">
                <Pricing standalone />
            </main>
        </div>
    );
};

export default PricingPage;
