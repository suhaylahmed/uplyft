import React from 'react';

/**
 * Interview Questions component
 */
const InterviewQuestions = ({ questions }) => {
    if (!questions || questions.length === 0) {
        return <p className="text-muted text-sm">No interview questions available</p>;
    }

    return (
        <ul className="space-y-4">
            {questions.map((question, i) => {
                // Handle both string and object formats
                const questionText = typeof question === 'string' 
                    ? question 
                    : question?.question || JSON.stringify(question);
                
                return (
                    <li
                        key={i}
                        className="flex items-start gap-4 p-4 bg-[var(--bg-elevated)] rounded-xl"
                    >
                        <span className="flex-shrink-0 w-8 h-8 rounded-full bg-gradient-to-br from-[#2563b8] to-[#2563b8] text-white text-sm font-semibold flex items-center justify-center">
                            {i + 1}
                        </span>
                        <p className="text-secondary leading-relaxed pt-1">{questionText}</p>
                    </li>
                );
            })}
        </ul>
    );
};

export default InterviewQuestions;