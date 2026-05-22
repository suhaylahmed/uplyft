import React from 'react';
import { NavLink } from 'react-router-dom';

const Logo = ({ className = '', imgClassName = '', imgStyle = {}, filter = 'saturate(1.3)' } = {}) => {
    return (
        <NavLink to="/" className={`flex items-center z-50 group ${className}`}>
            <img
                src="/uplyft-logo.png"
                alt="Uplyft"
                className={`h-16 w-auto transition-all duration-300 group-hover:scale-105 ${imgClassName}`}
                style={{
                    maxWidth: '100%',
                    objectFit: 'contain',
                    mixBlendMode: 'multiply',
                    filter: filter,
                    ...imgStyle,
                }}
            />
        </NavLink>
    );
};

export default Logo;
