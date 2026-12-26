import React from "react";
import AdditionalResumeSections from "../AdditionalResumeSections.jsx";
import { visibleCertifications } from "../../lib/resumeBuilderData.js";

const clean = (arr) =>
    Array.isArray(arr) ? arr.filter((x) => (x ?? "").toString().trim()) : [];

export default function DataScienceTech({ resume }) {
    const r = resume || {};
    const certifications = visibleCertifications(r);
    const c = r.contact || {};

    const leftContact = [c.phone, c.location, c.email].filter((x) => (x ?? "").toString().trim());
    const rightContact = [c.website, c.linkedin].filter((x) => (x ?? "").toString().trim());

    return (
        <div style={{
            backgroundColor: "#fff",
            color: "#000",
            fontFamily: "'Georgia', 'Times New Roman', serif",
            padding: "36px 48px",
            maxWidth: "850px",
            margin: "0 auto",
            fontSize: "10.5pt",
            lineHeight: "1.3",
        }}>
            {/* Header — 3-column: left contact / center name+title / right links */}
            <div style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "flex-start",
                marginBottom: "6px",
            }}>
                {/* Left: phone, location, email */}
                <div style={{ fontSize: "9pt", color: "#333", lineHeight: "1.5", textAlign: "left", minWidth: "160px" }}>
                    {leftContact.map((item, i) => <div key={i}>{item}</div>)}
                </div>

                {/* Center: Name and Title */}
                <div style={{ textAlign: "center", flex: 1 }}>
                    <h1 style={{
                        fontSize: "24pt",
                        fontWeight: "bold",
                        margin: "0",
                        fontFamily: "'Georgia', 'Times New Roman', serif",
                    }}>
                        {(c.name || "").trim() || "Your Name"}
                    </h1>
                    {(r.summary || "").trim() && (r.summary || "").length < 80 ? (
                        <div style={{ fontSize: "11pt", fontStyle: "italic", color: "#003d60", marginTop: "2px" }}>
                            {r.summary}
                        </div>
                    ) : null}
                </div>

                {/* Right: portfolio, github, linkedin */}
                <div style={{ fontSize: "9pt", color: "#003d60", lineHeight: "1.5", textAlign: "right", minWidth: "160px" }}>
                    {rightContact.map((item, i) => <div key={i}>{item}</div>)}
                </div>
            </div>

            <hr style={{ border: "none", borderTop: "1px solid #999", margin: "4px 0 8px 0" }} />

            {/* Summary (shown as paragraph, only if long enough) */}
            {(r.summary || "").trim() && (r.summary || "").length >= 80 ? (
                <div style={{ fontSize: "10pt", lineHeight: "1.45", marginBottom: "10px", whiteSpace: "pre-wrap" }}>
                    {r.summary}
                </div>
            ) : null}

            {/* Skills — table layout like the data-science template */}
            {clean(r.skills).length ? (
                <DSSection title="Skills" accentColor="#003d60">
                    <table style={{ width: "100%", borderCollapse: "collapse" }}>
                        <tbody>
                            {clean(r.skills).map((s, i) => (
                                <tr key={i}>
                                    <td style={{
                                        fontWeight: "bold",
                                        fontSize: "10pt",
                                        padding: "2px 16px 2px 0",
                                        verticalAlign: "top",
                                        whiteSpace: "nowrap",
                                        width: "180px",
                                    }}>
                                        {(s.category || "").trim()}
                                    </td>
                                    <td style={{ fontSize: "10pt", padding: "2px 0", lineHeight: "1.4" }}>
                                        {clean(s.items).join(", ")}
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </DSSection>
            ) : null}

            {/* Technical Experience */}
            {clean(r.experience).length ? (
                <DSSection title="Technical Experience" accentColor="#003d60">
                    <div>
                        {clean(r.experience).map((job, i) => (
                            <div key={i} style={{ marginBottom: i < r.experience.length - 1 ? "10px" : 0 }}>
                                <FlexRow
                                    left={<strong>{(job.role || "").trim()}{(job.company || "").trim() ? ` / ${job.company}` : ""}</strong>}
                                    right={<strong>{(job.dates || "").trim()}</strong>}
                                />
                                {(job.company || "").trim() || (job.location || "").trim() ? (
                                    <FlexRow
                                        left={<em>{(job.company || "").trim()}</em>}
                                        right={<em>{(job.location || "").trim()}</em>}
                                    />
                                ) : null}
                                {clean(job.bullets).length ? (
                                    <ul style={{ margin: "3px 0 0 0", paddingLeft: "18px", listStyleType: "disc" }}>
                                        {clean(job.bullets).map((b, j) => (
                                            <li key={j} style={{ fontSize: "10pt", lineHeight: "1.45", marginBottom: "2px" }}>{b}</li>
                                        ))}
                                    </ul>
                                ) : null}
                            </div>
                        ))}
                    </div>
                </DSSection>
            ) : null}

            {/* Projects */}
            {clean(r.projects).length ? (
                <DSSection title="Projects" accentColor="#003d60">
                    <div>
                        {clean(r.projects).map((p, i) => (
                            <div key={i} style={{ marginBottom: i < r.projects.length - 1 ? "10px" : 0 }}>
                                <FlexRow
                                    left={<><strong>{(p.name || "").trim()}</strong>{(p.technologies || "").trim() ? <span style={{ fontWeight: "normal" }}> | <em>{p.technologies}</em></span> : null}</>}
                                    right=""
                                />
                                {(p.description || "").trim() ? (
                                    <p style={{ fontSize: "10pt", lineHeight: "1.4", margin: "2px 0 0 0", whiteSpace: "pre-wrap" }}>{p.description}</p>
                                ) : null}
                                {clean(p.bullets).length ? (
                                    <ul style={{ margin: "3px 0 0 0", paddingLeft: "18px", listStyleType: "disc" }}>
                                        {clean(p.bullets).map((b, j) => (
                                            <li key={j} style={{ fontSize: "10pt", lineHeight: "1.45", marginBottom: "2px" }}>{b}</li>
                                        ))}
                                    </ul>
                                ) : null}
                            </div>
                        ))}
                    </div>
                </DSSection>
            ) : null}

            {/* Education */}
            {clean(r.education).length ? (
                <DSSection title="Education" accentColor="#003d60">
                    <div>
                        {clean(r.education).map((e, i) => (
                            <div key={i} style={{ marginBottom: i < r.education.length - 1 ? "6px" : 0 }}>
                                <FlexRow
                                    left={<strong>{(e.institution || "").trim()}</strong>}
                                    right={<span>{(e.dates || "").trim()}</span>}
                                />
                                <FlexRow
                                    left={<em>{(e.degree || "").trim()}{(e.gpa || "").trim() ? ` — GPA: ${e.gpa}` : ""}</em>}
                                    right=""
                                />
                                {clean(e.details).length ? (
                                    <ul style={{ margin: "2px 0 0 0", paddingLeft: "18px", listStyleType: "disc" }}>
                                        {clean(e.details).map((d, j) => (
                                            <li key={j} style={{ fontSize: "10pt", lineHeight: "1.4" }}>{d}</li>
                                        ))}
                                    </ul>
                                ) : null}
                            </div>
                        ))}
                    </div>
                </DSSection>
            ) : null}

            {/* Certifications */}
            {certifications.length ? (
                <DSSection title="Certifications" accentColor="#003d60">
                    <div>
                        {certifications.map((cert, i) => (
                            <div key={i} style={{ marginBottom: i < certifications.length - 1 ? "5px" : 0 }}>
                                <FlexRow
                                    left={<strong>{(cert.name || "").trim()}</strong>}
                                    right={<span>{(cert.date || "").trim()}</span>}
                                />
                                {(cert.issuer || "").trim() ? (
                                    <div style={{ fontSize: "10pt", color: "#444" }}>{cert.issuer}</div>
                                ) : null}
                                {cert.credential_id?.trim() ? (
                                  <div style={{ fontSize: "9pt", color: "#555" }}>Credential ID: {cert.credential_id}</div>
                                ) : null}
                            </div>
                        ))}
                    </div>
                </DSSection>
            ) : null}

            <AdditionalResumeSections resume={r} Section={DSSection} />
        </div>
    );
}

function DSSection({ title, accentColor = "#003d60", children }) {
    return (
        <section style={{ marginTop: "12px" }}>
            <div style={{
                fontSize: "11pt",
                fontWeight: "bold",
                color: accentColor,
                fontVariant: "small-caps",
                letterSpacing: "0.5px",
                borderBottom: `1px solid ${accentColor}`,
                paddingBottom: "2px",
                marginBottom: "6px",
            }}>
                {title}
            </div>
            {children}
        </section>
    );
}

function FlexRow({ left, right }) {
    const R = typeof right === "string" ? right.trim() : right;
    return (
        <div style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "baseline",
            gap: "12px",
            fontSize: "10.5pt",
            lineHeight: "1.3",
        }}>
            <div>{left}</div>
            {R ? <div style={{ textAlign: "right", flexShrink: 0 }}>{R}</div> : null}
        </div>
    );
}
