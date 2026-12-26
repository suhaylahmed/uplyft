import React from "react";
import AdditionalResumeSections from "../AdditionalResumeSections.jsx";
import { visibleCertifications } from "../../lib/resumeBuilderData.js";
import { Phone, Mail, MapPin, Link2, Briefcase } from "lucide-react";

const clean = (arr) =>
    Array.isArray(arr) ? arr.filter((x) => (x ?? "").toString().trim()) : [];

export default function ModernSidebar({ resume }) {
    const r = resume || {};
    const certifications = visibleCertifications(r);
    const c = r.contact || {};

    const sidebarBg = "#0a1628";
    const sidebarText = "#e2e8f0";
    const sidebarAccent = "#94a3b8";
    const sidebarHeading = "#fff";
    const mainBg = "#f8fafc";
    const mainText = "#1e293b";

    return (
        <div style={{
            display: "flex",
            maxWidth: "850px",
            margin: "0 auto",
            fontFamily: "'Segoe UI', 'Helvetica Neue', Arial, sans-serif",
            fontSize: "10pt",
            lineHeight: "1.35",
            minHeight: "1100px",
            overflow: "hidden",
        }}>
            {/* ─── LEFT SIDEBAR ─── */}
            <div style={{
                width: "240px",
                flexShrink: 0,
                backgroundColor: sidebarBg,
                color: sidebarText,
                padding: "32px 20px",
            }}>
                {/* Personal Info */}
                <SidebarSection title="Personal Info" color={sidebarHeading}>
                    <div style={{ marginTop: "8px" }}>
                        {c.phone && (
                            <SidebarItem Icon={Phone} text={c.phone} />
                        )}
                        {c.email && (
                            <SidebarItem Icon={Mail} text={c.email} />
                        )}
                        {c.location && (
                            <SidebarItem Icon={MapPin} text={c.location} />
                        )}
                    </div>
                </SidebarSection>

                {/* Links */}
                {(c.website || c.linkedin) ? (
                    <SidebarSection title="Links" color={sidebarHeading}>
                        <div style={{ marginTop: "8px" }}>
                            {c.website && <SidebarItem Icon={Link2} text={c.website} />}
                            {c.linkedin && <SidebarItem Icon={Briefcase} text={c.linkedin} />}
                        </div>
                    </SidebarSection>
                ) : null}

                {/* Skills */}
                {clean(r.skills).length ? (
                    <SidebarSection title="Skills" color={sidebarHeading}>
                        <div style={{ marginTop: "8px" }}>
                            {clean(r.skills).map((s, i) => (
                                <div key={i} style={{ marginBottom: "8px" }}>
                                    {(s.category || "").trim() ? (
                                        <div style={{ fontSize: "8.5pt", color: sidebarAccent, textTransform: "uppercase", letterSpacing: "0.5px", marginBottom: "3px" }}>
                                            {s.category}
                                        </div>
                                    ) : null}
                                    {clean(s.items).map((item, j) => (
                                        <div key={j} style={{ display: "flex", alignItems: "center", gap: "6px", marginBottom: "3px" }}>
                                            <div style={{
                                                width: "8px",
                                                height: "8px",
                                                borderRadius: "50%",
                                                border: `1.5px solid ${sidebarAccent}`,
                                                flexShrink: 0,
                                            }} />
                                            <span style={{ fontSize: "9pt" }}>{item}</span>
                                        </div>
                                    ))}
                                </div>
                            ))}
                        </div>
                    </SidebarSection>
                ) : null}
            </div>

            {/* ─── RIGHT MAIN CONTENT ─── */}
            <div style={{
                flex: 1,
                backgroundColor: mainBg,
                color: mainText,
                padding: "32px 28px",
            }}>
                {/* Header: name, title, short desc */}
                <div style={{ marginBottom: "16px" }}>
                    <h1 style={{
                        fontSize: "26pt",
                        fontWeight: "700",
                        margin: "0 0 2px 0",
                        color: "#0f172a",
                    }}>
                        {(c.name || "").trim() || "Your Name"}
                    </h1>
                    {(r.summary || "").trim() ? (
                        <p style={{
                            fontSize: "9.5pt",
                            color: "#64748b",
                            margin: "6px 0 0 0",
                            lineHeight: "1.5",
                            whiteSpace: "pre-wrap",
                        }}>
                            {r.summary}
                        </p>
                    ) : null}
                </div>

                {/* Work Experience */}
                {clean(r.experience).length ? (
                    <MainSection title="Work Experience">
                        {clean(r.experience).map((job, i) => (
                            <div key={i} style={{ marginBottom: i < r.experience.length - 1 ? "12px" : 0 }}>
                                <div style={{ fontSize: "10.5pt", fontWeight: "bold" }}>
                                    {(job.company || "").trim()}{(job.role || "").trim() ? `, ${job.role}` : ""}
                                </div>
                                <div style={{ fontSize: "9pt", color: "#64748b", marginTop: "1px" }}>
                                    {(job.dates || "").trim()}
                                    {(job.location || "").trim() ? ` — ${job.location}` : ""}
                                </div>
                                {clean(job.bullets).length ? (
                                    <ul style={{ margin: "4px 0 0 0", paddingLeft: "16px", listStyleType: "disc" }}>
                                        {clean(job.bullets).map((b, j) => (
                                            <li key={j} style={{ fontSize: "9.5pt", lineHeight: "1.45", marginBottom: "2px", color: "#334155" }}>{b}</li>
                                        ))}
                                    </ul>
                                ) : null}
                            </div>
                        ))}
                    </MainSection>
                ) : null}

                {/* Projects */}
                {clean(r.projects).length ? (
                    <MainSection title="Projects">
                        {clean(r.projects).map((p, i) => (
                            <div key={i} style={{ marginBottom: i < r.projects.length - 1 ? "10px" : 0 }}>
                                <div style={{ fontSize: "10.5pt", fontWeight: "bold" }}>
                                    {(p.name || "").trim()}
                                    {(p.technologies || "").trim() ? <span style={{ fontWeight: "normal", color: "#64748b" }}> | {p.technologies}</span> : null}
                                </div>
                                {(p.description || "").trim() ? (
                                    <p style={{ fontSize: "9.5pt", color: "#334155", margin: "2px 0 0 0", lineHeight: "1.4" }}>{p.description}</p>
                                ) : null}
                                {clean(p.bullets).length ? (
                                    <ul style={{ margin: "3px 0 0 0", paddingLeft: "16px", listStyleType: "disc" }}>
                                        {clean(p.bullets).map((b, j) => (
                                            <li key={j} style={{ fontSize: "9.5pt", lineHeight: "1.45", marginBottom: "1px", color: "#334155" }}>{b}</li>
                                        ))}
                                    </ul>
                                ) : null}
                            </div>
                        ))}
                    </MainSection>
                ) : null}

                {/* Education */}
                {clean(r.education).length ? (
                    <MainSection title="Education">
                        {clean(r.education).map((e, i) => (
                            <div key={i} style={{ marginBottom: i < r.education.length - 1 ? "8px" : 0 }}>
                                <div style={{ fontSize: "10.5pt", fontWeight: "bold" }}>
                                    {(e.institution || "").trim()}{(e.degree || "").trim() ? ` (${e.degree})` : ""}
                                </div>
                                <div style={{ fontSize: "9pt", color: "#64748b", marginTop: "1px" }}>
                                    {(e.dates || "").trim()}
                                    {(e.gpa || "").trim() ? ` — GPA: ${e.gpa}` : ""}
                                </div>
                                {clean(e.details).length ? (
                                    <ul style={{ margin: "2px 0 0 0", paddingLeft: "16px", listStyleType: "disc" }}>
                                        {clean(e.details).map((d, j) => (
                                            <li key={j} style={{ fontSize: "9.5pt", lineHeight: "1.4", color: "#334155" }}>{d}</li>
                                        ))}
                                    </ul>
                                ) : null}
                            </div>
                        ))}
                    </MainSection>
                ) : null}

                {/* Certifications */}
                {certifications.length ? (
                    <MainSection title="Certifications">
                        {certifications.map((cert, i) => (
                            <div key={i} style={{ marginBottom: i < certifications.length - 1 ? "8px" : 0 }}>
                                <div style={{ fontSize: "10.5pt", fontWeight: "bold" }}>
                                    {(cert.name || "").trim()}
                                </div>
                                <div style={{ fontSize: "9pt", color: "#64748b", marginTop: "1px" }}>
                                    {[cert.issuer, cert.date].filter((x) => (x ?? "").trim()).join(" — ")}
                                </div>
                                {cert.credential_id?.trim() ? (
                                  <div style={{ fontSize: "9pt", color: "#555" }}>Credential ID: {cert.credential_id}</div>
                                ) : null}
                            </div>
                        ))}
                    </MainSection>
                ) : null}

                <AdditionalResumeSections resume={r} Section={MainSection} />
            </div>
        </div>
    );
}

function SidebarSection({ title, color, children }) {
    return (
        <div style={{ marginBottom: "20px" }}>
            <div style={{
                fontSize: "10pt",
                fontWeight: "600",
                color: color,
                letterSpacing: "0.3px",
                borderBottom: "1px solid rgba(255,255,255,0.15)",
                paddingBottom: "4px",
                marginBottom: "4px",
            }}>
                {title}
            </div>
            {children}
        </div>
    );
}

function SidebarItem({ Icon, text }) {
    return (
        <div style={{
            display: "flex",
            alignItems: "center",
            gap: "8px",
            fontSize: "9pt",
            marginBottom: "6px",
            wordBreak: "break-all",
        }}>
            <Icon style={{ width: "12px", height: "12px", flexShrink: 0 }} />
            <span>{text}</span>
        </div>
    );
}

function MainSection({ title, children }) {
    return (
        <section style={{ marginTop: "14px" }}>
            <div style={{
                fontSize: "11pt",
                fontWeight: "bold",
                color: "#0f172a",
                borderBottom: "1px solid #cbd5e1",
                paddingBottom: "3px",
                marginBottom: "8px",
            }}>
                {title}
            </div>
            {children}
        </section>
    );
}
