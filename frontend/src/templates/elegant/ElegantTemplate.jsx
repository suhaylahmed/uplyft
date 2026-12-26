import React from "react";
import AdditionalResumeSections from "../AdditionalResumeSections.jsx";
import { visibleCertifications } from "../../lib/resumeBuilderData.js";
import { Star } from "lucide-react";

const clean = (arr) =>
    Array.isArray(arr) ? arr.filter((x) => (x ?? "").toString().trim()) : [];

export default function ElegantTemplate({ resume }) {
    const r = resume || {};
    const certifications = visibleCertifications(r);
    const c = r.contact || {};

    const accentBlue = "#0056b3";

    return (
        <div style={{
            backgroundColor: "#fff",
            color: "#1a1a1a",
            fontFamily: "'Palatino Linotype', 'Book Antiqua', 'Palatino', 'Georgia', serif",
            padding: "40px 52px",
            maxWidth: "850px",
            margin: "0 auto",
            fontSize: "10.5pt",
            lineHeight: "1.35",
        }}>
            {/* Header — centered name in bold italic blue */}
            <div style={{ textAlign: "center", marginBottom: "8px" }}>
                <h1 style={{
                    fontSize: "26pt",
                    fontWeight: "bold",
                    fontStyle: "italic",
                    margin: "0",
                    color: accentBlue,
                    fontFamily: "'Palatino Linotype', 'Book Antiqua', 'Palatino', 'Georgia', serif",
                }}>
                    {(c.name || "").trim() || "Your Name"}
                </h1>

                {/* Contact details with decorative separators */}
                <div style={{
                    fontSize: "9.5pt",
                    color: accentBlue,
                    marginTop: "6px",
                    lineHeight: "1.5",
                    fontStyle: "italic",
                }}>
                    {[
                        c.location && `${c.location}`,
                        c.email,
                        c.phone,
                    ].filter(Boolean).join("  |  ")}
                </div>
                {(c.linkedin || c.website) ? (
                    <div style={{
                        fontSize: "9.5pt",
                        color: accentBlue,
                        fontStyle: "italic",
                    }}>
                        {[c.linkedin, c.website].filter(Boolean).join("  |  ")}
                    </div>
                ) : null}
            </div>

            {/* Education */}
            {clean(r.education).length ? (
                <ElegantSection title="Education" accentColor={accentBlue}>
                    <div>
                        {clean(r.education).map((e, i) => (
                            <div key={i} style={{ marginBottom: i < r.education.length - 1 ? "10px" : 0 }}>
                                <ElegantRow
                                    left={<strong>{(e.degree || "").trim()}</strong>}
                                    right={<em>{(e.institution || "").trim()}</em>}
                                />
                                <ElegantRow
                                    left={<em style={{ color: "#555" }}>{(e.degree || "").trim() ? "Degree program" : ""}</em>}
                                    right={<span style={{ color: "#555" }}>{(e.dates || "").trim()}</span>}
                                />
                                {(e.gpa || "").trim() ? (
                                    <div style={{ fontSize: "10pt", color: "#555", fontStyle: "italic" }}>
                                        GPA: {e.gpa}
                                    </div>
                                ) : null}
                                {clean(e.details).length ? (
                                    <ul style={{ margin: "3px 0 0 0", paddingLeft: "18px", listStyleType: "disc" }}>
                                        {clean(e.details).map((d, j) => (
                                            <li key={j} style={{ fontSize: "10pt", lineHeight: "1.4", fontStyle: "italic" }}>{d}</li>
                                        ))}
                                    </ul>
                                ) : null}
                            </div>
                        ))}
                    </div>
                </ElegantSection>
            ) : null}

            {/* Experience */}
            {clean(r.experience).length ? (
                <ElegantSection title="Work Experience" accentColor={accentBlue}>
                    <div>
                        {clean(r.experience).map((job, i) => (
                            <div key={i} style={{ marginBottom: i < r.experience.length - 1 ? "12px" : 0 }}>
                                <ElegantRow
                                    left={<strong>{(job.company || "").trim()}</strong>}
                                    right={<span>{(job.dates || "").trim()}</span>}
                                />
                                <ElegantRow
                                    left={<em>{(job.role || "").trim()}</em>}
                                    right={<em style={{ color: "#555" }}>{(job.location || "").trim()}</em>}
                                />
                                {clean(job.bullets).length ? (
                                    <ul style={{ margin: "4px 0 0 0", paddingLeft: "18px", listStyleType: "disc" }}>
                                        {clean(job.bullets).map((b, j) => (
                                            <li key={j} style={{ fontSize: "10pt", lineHeight: "1.5", marginBottom: "2px" }}>{b}</li>
                                        ))}
                                    </ul>
                                ) : null}
                            </div>
                        ))}
                    </div>
                </ElegantSection>
            ) : null}

            {/* Projects */}
            {clean(r.projects).length ? (
                <ElegantSection title="Projects" accentColor={accentBlue}>
                    <div>
                        {clean(r.projects).map((p, i) => (
                            <div key={i} style={{ marginBottom: i < r.projects.length - 1 ? "10px" : 0 }}>
                                <div style={{ fontSize: "10.5pt" }}>
                                    <strong>{(p.name || "").trim()}</strong>
                                    {(p.technologies || "").trim() ? <span style={{ fontStyle: "italic", color: "#555" }}> — {p.technologies}</span> : null}
                                </div>
                                {(p.description || "").trim() ? (
                                    <p style={{ fontSize: "10pt", lineHeight: "1.4", margin: "2px 0 0 0", fontStyle: "italic", color: "#333" }}>{p.description}</p>
                                ) : null}
                                {clean(p.bullets).length ? (
                                    <ul style={{ margin: "3px 0 0 0", paddingLeft: "18px", listStyleType: "disc" }}>
                                        {clean(p.bullets).map((b, j) => (
                                            <li key={j} style={{ fontSize: "10pt", lineHeight: "1.5", marginBottom: "2px" }}>{b}</li>
                                        ))}
                                    </ul>
                                ) : null}
                            </div>
                        ))}
                    </div>
                </ElegantSection>
            ) : null}

            {/* Skills */}
            {clean(r.skills).length ? (
                <ElegantSection title="Skills" accentColor={accentBlue}>
                    <div>
                        {clean(r.skills).map((s, i) => (
                            <div key={i} style={{ fontSize: "10pt", lineHeight: "1.45", marginBottom: "2px" }}>
                                <span style={{ fontWeight: "bold", color: accentBlue, fontStyle: "italic" }}>{(s.category || "").trim()}:</span>{" "}
                                {clean(s.items).join(", ")}
                            </div>
                        ))}
                    </div>
                </ElegantSection>
            ) : null}

            {/* Certifications */}
            {certifications.length ? (
                <ElegantSection title="Certifications" accentColor={accentBlue}>
                    <div>
                        {certifications.map((cert, i) => (
                            <div key={i} style={{ marginBottom: i < certifications.length - 1 ? "6px" : 0 }}>
                                <ElegantRow
                                    left={<strong>{(cert.name || "").trim()}</strong>}
                                    right={<em style={{ color: "#555" }}>{(cert.date || "").trim()}</em>}
                                />
                                {(cert.issuer || "").trim() ? (
                                    <div style={{ fontSize: "10pt", fontStyle: "italic", color: "#555" }}>{cert.issuer}</div>
                                ) : null}
                                {cert.credential_id?.trim() ? (
                                  <div style={{ fontSize: "9pt", color: "#555" }}>Credential ID: {cert.credential_id}</div>
                                ) : null}
                            </div>
                        ))}
                    </div>
                </ElegantSection>
            ) : null}

            <AdditionalResumeSections resume={r} Section={ElegantSection} accentColor={accentBlue} />

            {/* Summary */}
            {(r.summary || "").trim() ? (
                <ElegantSection title="Summary" accentColor={accentBlue}>
                    <p style={{ fontSize: "10pt", lineHeight: "1.5", margin: 0, whiteSpace: "pre-wrap", fontStyle: "italic" }}>
                        {r.summary}
                    </p>
                </ElegantSection>
            ) : null}
        </div>
    );
}

function ElegantSection({ title, accentColor, children }) {
    return (
        <section style={{ marginTop: "14px" }}>
            <div style={{
                fontSize: "12pt",
                fontWeight: "bold",
                color: accentColor,
                textDecoration: "underline",
                textDecorationColor: accentColor,
                textUnderlineOffset: "3px",
                marginBottom: "6px",
                fontStyle: "italic",
            }}>
                {title}
            </div>
            <hr style={{ border: "none", borderTop: `1.5px solid ${accentColor}`, margin: "-2px 0 8px 0" }} />
            {children}
        </section>
    );
}

function ElegantRow({ left, right }) {
    return (
        <div style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "baseline",
            gap: "12px",
            fontSize: "10.5pt",
            lineHeight: "1.35",
        }}>
            <div>{left}</div>
            <div style={{ textAlign: "right", flexShrink: 0 }}>{right}</div>
        </div>
    );
}
