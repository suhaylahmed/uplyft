import React from "react";
import AdditionalResumeSections from "../AdditionalResumeSections.jsx";
import { visibleCertifications } from "../../lib/resumeBuilderData.js";
import { Phone, Mail, Link2, Globe, MapPin } from "lucide-react";

const clean = (arr) =>
    Array.isArray(arr) ? arr.filter((x) => (x ?? "").toString().trim()) : [];

export default function SweTemplate({ resume }) {
    const r = resume || {};
    const certifications = visibleCertifications(r);
    const c = r.contact || {};

    return (
        <div style={{
            backgroundColor: "#fff",
            color: "#000",
            fontFamily: "'Inter', 'Helvetica Neue', 'Arial', sans-serif",
            padding: "36px 48px",
            maxWidth: "850px",
            margin: "0 auto",
            fontSize: "10pt",
            lineHeight: "1.3",
        }}>
            {/* Header — clean centered name with icon-style contact */}
            <div style={{ textAlign: "center", marginBottom: "4px" }}>
                <h1 style={{
                    fontSize: "24pt",
                    fontWeight: "700",
                    margin: "0",
                    letterSpacing: "-0.5px",
                }}>
                    {(c.name || "").trim() || "First Last"}
                </h1>
                <div style={{
                    display: "flex",
                    justifyContent: "center",
                    flexWrap: "wrap",
                    gap: "12px",
                    marginTop: "6px",
                    fontSize: "9.5pt",
                    color: "#333",
                }}>
                    {c.phone && (
                        <span style={{ display: "flex", alignItems: "center", gap: "4px" }}>
                            <Phone style={{ width: "12px", height: "12px" }} /> {c.phone}
                        </span>
                    )}
                    {c.email && (
                        <span style={{ display: "flex", alignItems: "center", gap: "4px" }}>
                            <Mail style={{ width: "12px", height: "12px" }} /> {c.email}
                        </span>
                    )}
                    {c.linkedin && (
                        <span style={{ display: "flex", alignItems: "center", gap: "4px" }}>
                            <Link2 style={{ width: "12px", height: "12px" }} /> {c.linkedin}
                        </span>
                    )}
                    {c.website && (
                        <span style={{ display: "flex", alignItems: "center", gap: "4px" }}>
                            <Globe style={{ width: "12px", height: "12px" }} /> {c.website}
                        </span>
                    )}
                    {c.location && (
                        <span style={{ display: "flex", alignItems: "center", gap: "4px" }}>
                            <MapPin style={{ width: "12px", height: "12px" }} /> {c.location}
                        </span>
                    )}
                </div>
            </div>

            {r.summary?.trim() ? (
                <SWESection title="Summary">
                    <p style={{ margin: 0, whiteSpace: "pre-wrap" }}>{r.summary}</p>
                </SWESection>
            ) : null}

            {/* Education — SWE resumes put education first */}
            {clean(r.education).length ? (
                <SWESection title="Education">
                    <div>
                        {clean(r.education).map((e, i) => (
                            <div key={i} style={{ marginBottom: i < r.education.length - 1 ? "6px" : 0 }}>
                                <FlexRow
                                    left={<strong>{(e.institution || "").trim()}</strong>}
                                    right={<span>{(e.dates || "").trim()}</span>}
                                />
                                <FlexRow
                                    left={<em>{(e.degree || "").trim()}{(e.gpa || "").trim() ? ` (GPA: ${e.gpa})` : ""}</em>}
                                    right={<em>{(e.location || "").trim()}</em>}
                                />
                                {clean(e.details).length ? (
                                    <ul style={{ margin: "3px 0 0 0", paddingLeft: "20px", listStyleType: "disc" }}>
                                        {clean(e.details).map((d, j) => (
                                            <li key={j} style={{ fontSize: "9.5pt", lineHeight: "1.4" }}>{d}</li>
                                        ))}
                                    </ul>
                                ) : null}
                            </div>
                        ))}
                    </div>
                </SWESection>
            ) : null}

            {/* Experience */}
            {clean(r.experience).length ? (
                <SWESection title="Experience">
                    <div>
                        {clean(r.experience).map((job, i) => (
                            <div key={i} style={{ marginBottom: i < r.experience.length - 1 ? "10px" : 0 }}>
                                <FlexRow
                                    left={<strong>{(job.company || "").trim()}</strong>}
                                    right={<span>{(job.dates || "").trim()}</span>}
                                />
                                <FlexRow
                                    left={<em>{(job.role || "").trim()}</em>}
                                    right={<em>{(job.location || "").trim()}</em>}
                                />
                                {clean(job.bullets).length ? (
                                    <ul style={{ margin: "3px 0 0 0", paddingLeft: "20px", listStyleType: "disc" }}>
                                        {clean(job.bullets).map((b, j) => (
                                            <li key={j} style={{ fontSize: "9.5pt", lineHeight: "1.45", marginBottom: "2px" }}>{b}</li>
                                        ))}
                                    </ul>
                                ) : null}
                            </div>
                        ))}
                    </div>
                </SWESection>
            ) : null}

            {/* Projects */}
            {clean(r.projects).length ? (
                <SWESection title="Projects">
                    <div>
                        {clean(r.projects).map((p, i) => (
                            <div key={i} style={{ marginBottom: i < r.projects.length - 1 ? "10px" : 0 }}>
                                <div style={{ fontSize: "10pt" }}>
                                    <strong>{(p.name || "").trim()}</strong>
                                    {(p.technologies || "").trim() ? (
                                        <span style={{ color: "#555" }}> | <em>{p.technologies}</em></span>
                                    ) : null}
                                </div>
                                {(p.description || "").trim() ? (
                                    <p style={{ fontSize: "9.5pt", lineHeight: "1.4", margin: "2px 0 0 0", color: "#333" }}>{p.description}</p>
                                ) : null}
                                {clean(p.bullets).length ? (
                                    <ul style={{ margin: "3px 0 0 0", paddingLeft: "20px", listStyleType: "disc" }}>
                                        {clean(p.bullets).map((b, j) => (
                                            <li key={j} style={{ fontSize: "9.5pt", lineHeight: "1.45", marginBottom: "2px" }}>{b}</li>
                                        ))}
                                    </ul>
                                ) : null}
                            </div>
                        ))}
                    </div>
                </SWESection>
            ) : null}

            {/* Technical Skills */}
            {clean(r.skills).length ? (
                <SWESection title="Technical Skills">
                    <div>
                        {clean(r.skills).map((s, i) => (
                            <div key={i} style={{ fontSize: "9.5pt", lineHeight: "1.45", marginBottom: "2px" }}>
                                <strong>{(s.category || "").trim()}:</strong>{" "}
                                {clean(s.items).join(", ")}
                            </div>
                        ))}
                    </div>
                </SWESection>
            ) : null}

            {/* Certifications */}
            {certifications.length ? (
                <SWESection title="Certifications">
                    <div>
                        {certifications.map((cert, i) => (
                            <div key={i} style={{ marginBottom: i < certifications.length - 1 ? "5px" : 0 }}>
                                <FlexRow
                                    left={<strong>{(cert.name || "").trim()}</strong>}
                                    right={<span>{(cert.date || "").trim()}</span>}
                                />
                                {(cert.issuer || "").trim() ? (
                                    <div style={{ fontSize: "9.5pt", color: "#555" }}>{cert.issuer}</div>
                                ) : null}
                                {cert.credential_id?.trim() ? (
                                  <div style={{ fontSize: "9pt", color: "#555" }}>Credential ID: {cert.credential_id}</div>
                                ) : null}
                            </div>
                        ))}
                    </div>
                </SWESection>
            ) : null}

            <AdditionalResumeSections resume={r} Section={SWESection} />
        </div>
    );
}

function SWESection({ title, children }) {
    return (
        <section style={{ marginTop: "10px" }}>
            <div style={{
                fontSize: "11pt",
                fontWeight: "bold",
                borderBottom: "1px solid #000",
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
            fontSize: "10pt",
            lineHeight: "1.3",
        }}>
            <div>{left}</div>
            {R ? <div style={{ textAlign: "right", flexShrink: 0 }}>{R}</div> : null}
        </div>
    );
}
