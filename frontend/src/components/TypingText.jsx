import React, { useState, useEffect } from 'react';

/**
 * Typing text animation component
 */
const TypingText = ({ text, speed = 50 }) => {
    const [displayedText, setDisplayedText] = useState('');
    const [index, setIndex] = useState(0);

    useEffect(() => {
        if (index < text.length) {
            const timer = setTimeout(() => {
                setDisplayedText(prev => prev + text[index]);
                setIndex(prev => prev + 1);
            }, speed);
            return () => clearTimeout(timer);
        }
    }, [index, text, speed]);

    return (
        <span className="text-secondary">
            {displayedText}
            {index < text.length && (
                <span className="inline-block w-0.5 h-5 bg-[var(--accent-primary)] ml-0.5 animate-pulse" />
            )}
        </span>
    );
};

export default TypingText;