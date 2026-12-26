import React from "react";
import AdditionalResumeSections from "../AdditionalResumeSections.jsx";
import { visibleCertifications } from "../../lib/resumeBuilderData.js";
import { Mail, Phone, MapPin, Link2, Calendar } from "lucide-react";

const clean = (arr) =>
    Array.isArray(arr) ? arr.filter((x) => (x ?? "").toString().trim()) : [];

export default function BusinessCV({ resume }) {
    const r = resume || {};
    const certifications = visibleCertifications(r);
    const c = r.contact || {};

    const accentPurple = "#4B0082";
    const lightPurple = "#6a1cb7";

    return (
        <div style={{
            backgroundColor: "#fff",
            color: "#1a1a1a",
            fontFamily: "'Segoe UI', 'Helvetica Neue', 'Arial', sans-serif",
            padding: "36px 48px",
            maxWidth: "850px",
            margin: "0 auto",
            fontSize: "10.5pt",
            lineHeight: "1.35",
        }}>
            {/* Header — name and contact */}
            <div style={{ marginBottom: "12px" }}>
                <h1 style={{
                    fontSize: "28pt",
                    fontWeight: "700",
                    margin: "0 0 4px 0",
                    color: accentPurple,
                }}>
                    {(c.name || "").trim() || "Your Name"}
                </h1>

                {/* Contact row with icons */}
                <div style={{
                    display: "flex",
                    flexWrap: "wrap",
                    gap: "16px",
                    fontSize: "9pt",
                    color: "#555",
                    marginTop: "4px",
                }}>
                    {c.email && (
                        <span style={{ display: "flex", alignItems: "center", gap: "5px" }}>
                            <Mail style={{ color: accentPurple, width: "12px", height: "12px" }} /> {c.email}
                        </span>
                    )}
                    {c.phone && (
                        <span style={{ display: "flex", alignItems: "center", gap: "5px" }}>
                            <Phone style={{ color: accentPurple, width: "12px", height: "12px" }} /> {c.phone}
                        </span>
                    )}
                    {c.location && (
                        <span style={{ display: "flex", alignItems: "center", gap: "5px" }}>
                            <MapPin style={{ color: accentPurple, width: "12px", height: "12px" }} /> {c.location}
                        </span>
                    )}
                    {c.linkedin && (
                        <span style={{ display: "flex", alignItems: "center", gap: "5px" }}>
                            <Link2 style={{ color: accentPurple, width: "12px", height: "12px" }} /> {c.linkedin}
                        </span>
                    )}
                    {c.website && (
                        <span style={{ display: "flex", alignItems: "center", gap: "5px" }}>
                            <Link2 style={{ color: accentPurple, width: "12px", height: "12px" }} /> {c.website}
                        </span>
                    )}
                </div>
            </div>

            {/* Summary / Profile */}
            {(r.summary || "").trim() ? (
                <BizSection title="Profile" accentColor={accentPurple}>
                    <p style={{
                        fontSize: "10pt",
                        lineHeight: "1.55",
                        margin: 0,
                        whiteSpace: "pre-wrap",
                        color: "#333",
                    }}>
                        {r.summary}
                    </p>
                </BizSection>
            ) : null}

            {/* Experience */}
            {clean(r.experience).length ? (
                <BizSection title="Experience" accentColor={accentPurple}>
                    <div>
                        {clean(r.experience).map((job, i) => (
                            <div key={i} style={{
                                marginBottom: i < r.experience.length - 1 ? "14px" : 0,
                                paddingBottom: i < r.experience.length - 1 ? "14px" : 0,
                                borderBottom: i < r.experience.length - 1 ? "1px dashed #ddd" : "none",
                            }}>
                                <div style={{ fontSize: "11pt", fontWeight: "bold", color: "#1a1a1a" }}>
                                    {(job.role || "").trim()}{(job.company || "").trim() ? `, ${job.company}` : ""}
                                </div>
                                <div style={{
                                    display: "flex",
                                    gap: "12px",
                                    fontSize: "9pt",
                                    color: "#888",
                                    marginTop: "2px",
                                }}>
                                    {(job.dates || "").trim() && (
                                        <span style={{ display: "flex", alignItems: "center", gap: "4px" }}>
                                            <Calendar style={{ color: lightPurple, width: "12px", height: "12px" }} /> {job.dates}
                                        </span>
                                    )}
                                    {(job.location || "").trim() && (
                                        <span style={{ display: "flex", alignItems: "center", gap: "4px" }}>
                                            <MapPin style={{ color: lightPurple, width: "12px", height: "12px" }} /> {job.location}
                                        </span>
                                    )}
                                </div>
                                {clean(job.bullets).length ? (
                                    <ul style={{
                                        margin: "6px 0 0 0",
                                        paddingLeft: "18px",
                                        listStyleType: "disc",
                                    }}>
                                        {clean(job.bullets).map((b, j) => (
                                            <li key={j} style={{ fontSize: "10pt", lineHeight: "1.5", marginBottom: "3px", color: "#333" }}>{b}</li>
                                        ))}
                                    </ul>
                                ) : null}
                            </div>
                        ))}
                    </div>
                </BizSection>
            ) : null}

            {/* Education */}
            {clean(r.education).length ? (
                <BizSection title="Education" accentColor={accentPurple}>
                    <div>
                        {clean(r.education).map((e, i) => (
                            <div key={i} style={{ marginBottom: i < r.education.length - 1 ? "10px" : 0 }}>
                                <div style={{ fontSize: "10.5pt", fontWeight: "bold" }}>
                                    {(e.degree || "").trim()}{(e.institution || "").trim() ? `, ${e.institution}` : ""}
                                </div>
                                <div style={{ fontSize: "9pt", color: "#888", marginTop: "1px" }}>
                                    {(e.dates || "").trim()}
                                    {(e.gpa || "").trim() ? ` — GPA: ${e.gpa}` : ""}
                                </div>
                                {clean(e.details).length ? (
                                    <ul style={{ margin: "3px 0 0 0", paddingLeft: "18px", listStyleType: "disc" }}>
                                        {clean(e.details).map((d, j) => (
                                            <li key={j} style={{ fontSize: "10pt", lineHeight: "1.4", color: "#333" }}>{d}</li>
                                        ))}
                                    </ul>
                                ) : null}
                            </div>
                        ))}
                    </div>
                </BizSection>
            ) : null}

            {/* Projects */}
            {clean(r.projects).length ? (
                <BizSection title="Projects" accentColor={accentPurple}>
                    <div>
                        {clean(r.projects).map((p, i) => (
                            <div key={i} style={{ marginBottom: i < r.projects.length - 1 ? "10px" : 0 }}>
                                <div style={{ fontSize: "10.5pt", fontWeight: "bold" }}>
                                    {(p.name || "").trim()}
                                    {(p.technologies || "").trim() ? <span style={{ fontWeight: "normal", color: "#777" }}> — {p.technologies}</span> : null}
                                </div>
                                {(p.description || "").trim() ? (
                                    <p style={{ fontSize: "10pt", lineHeight: "1.4", margin: "2px 0 0 0", color: "#333" }}>{p.description}</p>
                                ) : null}
                                {clean(p.bullets).length ? (
                                    <ul style={{ margin: "3px 0 0 0", paddingLeft: "18px", listStyleType: "disc" }}>
                                        {clean(p.bullets).map((b, j) => (
                                            <li key={j} style={{ fontSize: "10pt", lineHeight: "1.5", marginBottom: "2px", color: "#333" }}>{b}</li>
                                        ))}
                                    </ul>
                                ) : null}
                            </div>
                        ))}
                    </div>
                </BizSection>
            ) : null}

            {/* Skills — two-column layout */}
            {clean(r.skills).length ? (
                <BizSection title="Skills" accentColor={accentPurple}>
                    <div style={{ display: "flex", flexWrap: "wrap", gap: "6px" }}>
                        {clean(r.skills).flatMap((s) =>
                            clean(s.items).map((item, j) => (
                                <span key={`${s.category}-${j}`} style={{
                                    display: "inline-block",
                                    fontSize: "9pt",
                                    padding: "3px 10px",
                                    borderRadius: "12px",
                                    backgroundColor: "#f3e8ff",
                                    color: accentPurple,
                                    fontWeight: "500",
                                }}>
                                    {item}
                                </span>
                            ))
                        )}
                    </div>
                </BizSection>
            ) : null}

            {/* Certifications */}
            {certifications.length ? (
                <BizSection title="Certifications" accentColor={accentPurple}>
                    <div>
                        {certifications.map((cert, i) => (
                            <div key={i} style={{ marginBottom: i < certifications.length - 1 ? "8px" : 0 }}>
                                <div style={{ fontSize: "10.5pt", fontWeight: "bold" }}>
                                    {(cert.name || "").trim()}
                                </div>
                                <div style={{ fontSize: "9pt", color: "#888", marginTop: "1px" }}>
                                    {[cert.issuer, cert.date].filter((x) => (x ?? "").trim()).join(" — ")}
                                </div>
                                {cert.credential_id?.trim() ? (
                                  <div style={{ fontSize: "9pt", color: "#555" }}>Credential ID: {cert.credential_id}</div>
                                ) : null}
                            </div>
                        ))}
                    </div>
                </BizSection>
            ) : null}

            <AdditionalResumeSections resume={r} Section={BizSection} accentColor={accentPurple} />
        </div>
    );
}

function BizSection({ title, accentColor, children }) {
    return (
        <section style={{ marginTop: "16px" }}>
            <div style={{
                fontSize: "14pt",
                fontWeight: "bold",
                color: accentColor,
                marginBottom: "4px",
            }}>
                {title}
            </div>
            <hr style={{
                border: "none",
                borderTop: `3px solid ${accentColor}`,
                margin: "0 0 10px 0",
                width: "50px",
            }} />
            {children}
        </section>
    );
}
