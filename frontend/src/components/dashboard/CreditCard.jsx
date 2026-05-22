const CreditCard = ({ balance }) => {
    return (
        <div
            className="border rounded-2xl p-4 text-center flex flex-col justify-center min-h-[120px]"
            style={{
                background: 'linear-gradient(135deg, rgba(254,243,199,0.8) 0%, rgba(253,230,138,0.4) 100%)',
                borderColor: 'rgba(245,158,11,0.25)',
            }}
        >
            <p className="text-[10px] tracking-wide uppercase font-medium" style={{ color: '#92400e' }}>Credits</p>
            <p className="text-[28px] font-bold mt-1" style={{ color: '#d97706' }}>{balance ?? 0}</p>
            <p className="text-[9px]" style={{ color: '#b45309' }}>remaining</p>
        </div>
    );
};

export default CreditCard;
