import React from "react";
import AdditionalResumeSections from "../AdditionalResumeSections.jsx";
import { visibleCertifications } from "../../lib/resumeBuilderData.js";

function clean(arr) {
  return Array.isArray(arr) ? arr.filter((x) => (x ?? "").toString().trim()) : [];
}

function joinContact(contact) {
  if (!contact) return "";
  const parts = [
    contact.email,
    contact.phone,
    contact.website,
    contact.linkedin,
    contact.location,
  ].filter((x) => (x ?? "").toString().trim());
  return parts.join("  |  ");
}

export default function AtsClassic({ resume }) {
  const r = resume || {};
  const c = r.contact || {};

  const experience = clean(r.experience);
  const education = clean(r.education);
  const projects = clean(r.projects);
  const skills = clean(r.skills);
  const certifications = visibleCertifications(r);

  return (
    <div style={{
      backgroundColor: "#fff",
      color: "#000",
      fontFamily: "'Times New Roman', 'Georgia', serif",
      padding: "40px 48px",
      maxWidth: "850px",
      margin: "0 auto",
      fontSize: "11pt",
      lineHeight: "1.3",
    }}>
      {/* Header */}
      <div style={{ textAlign: "center", marginBottom: "4px" }}>
        <h1 style={{
          fontSize: "22pt",
          fontWeight: "bold",
          margin: 0,
          letterSpacing: "0.5px",
          textTransform: "uppercase",
        }}>
          {(c.name || "").trim() || "YOUR NAME"}
        </h1>
        <div style={{
          fontSize: "10pt",
          color: "#333",
          marginTop: "4px",
          letterSpacing: "0.3px",
        }}>
          {joinContact(c) || "email  |  phone  |  linkedin  |  location"}
        </div>
      </div>

      <HorizontalRule />

      {/* Summary / Objective */}
      {(r.summary || "").trim() ? (
        <Section title="SUMMARY">
          <p style={{ fontSize: "10.5pt", lineHeight: "1.45", margin: 0, whiteSpace: "pre-wrap" }}>
            {r.summary}
          </p>
        </Section>
      ) : null}

      {/* Education */}
      {education.length ? (
        <Section title="EDUCATION">
          <div>
            {education.map((e, i) => (
              <div key={i} style={{ marginBottom: i < education.length - 1 ? "8px" : 0 }}>
                <RowLeftRight
                  left={<strong>{(e.institution || "").trim()}</strong>}
                  right={<em>{(e.dates || "").trim()}</em>}
                />
                <RowLeftRight
                  left={<em>{(e.degree || "").trim()}</em>}
                  right={(e.gpa || "").trim() ? `GPA: ${e.gpa}` : ""}
                />
                {clean(e.details).length ? (
                  <ul style={{
                    margin: "3px 0 0 0",
                    paddingLeft: "20px",
                    listStyleType: "disc",
                  }}>
                    {clean(e.details).map((d, j) => (
                      <li key={j} style={{ fontSize: "10pt", lineHeight: "1.4", marginBottom: "1px" }}>{d}</li>
                    ))}
                  </ul>
                ) : null}
              </div>
            ))}
          </div>
        </Section>
      ) : null}

      {/* Experience */}
      {experience.length ? (
        <Section title="EXPERIENCE">
          <div>
            {experience.map((job, i) => (
              <div key={i} style={{ marginBottom: i < experience.length - 1 ? "10px" : 0 }}>
                <RowLeftRight
                  left={<strong>{(job.company || "").trim()}</strong>}
                  right={<strong>{(job.dates || "").trim()}</strong>}
                />
                <RowLeftRight
                  left={<em>{(job.role || "").trim()}</em>}
                  right={<em>{(job.location || "").trim()}</em>}
                />
                {clean(job.bullets).length ? (
                  <ul style={{
                    margin: "3px 0 0 0",
                    paddingLeft: "20px",
                    listStyleType: "disc",
                  }}>
                    {clean(job.bullets).map((b, j) => (
                      <li key={j} style={{ fontSize: "10pt", lineHeight: "1.45", marginBottom: "2px" }}>{b}</li>
                    ))}
                  </ul>
                ) : null}
              </div>
            ))}
          </div>
        </Section>
      ) : null}

      {/* Projects */}
      {projects.length ? (
        <Section title="PROJECTS">
          <div>
            {projects.map((p, i) => (
              <div key={i} style={{ marginBottom: i < projects.length - 1 ? "10px" : 0 }}>
                <RowLeftRight
                  left={<><strong>{(p.name || "").trim()}</strong>{(p.technologies || "").trim() ? <span style={{ fontWeight: "normal" }}> | <em>{p.technologies}</em></span> : null}</>}
                  right=""
                />
                {(p.description || "").trim() ? (
                  <p style={{ fontSize: "10pt", lineHeight: "1.4", margin: "2px 0 0 0", whiteSpace: "pre-wrap" }}>
                    {p.description}
                  </p>
                ) : null}
                {clean(p.bullets).length ? (
                  <ul style={{
                    margin: "3px 0 0 0",
                    paddingLeft: "20px",
                    listStyleType: "disc",
                  }}>
                    {clean(p.bullets).map((b, j) => (
                      <li key={j} style={{ fontSize: "10pt", lineHeight: "1.45", marginBottom: "2px" }}>{b}</li>
                    ))}
                  </ul>
                ) : null}
              </div>
            ))}
          </div>
        </Section>
      ) : null}

      {/* Skills */}
      {skills.length ? (
        <Section title="TECHNICAL SKILLS">
          <div>
            {skills.map((g, i) => (
              <div key={i} style={{ fontSize: "10pt", lineHeight: "1.45", marginBottom: "2px" }}>
                <strong>{(g.category || "").trim()}:</strong>{" "}
                {clean(g.items).join(", ")}
              </div>
            ))}
          </div>
        </Section>
      ) : null}

      {/* Certifications */}
      {certifications.length ? (
        <Section title="CERTIFICATIONS">
          <div>
            {certifications.map((cert, i) => (
              <div key={i} style={{ marginBottom: i < certifications.length - 1 ? "5px" : 0 }}>
                <RowLeftRight
                  left={<strong>{(cert.name || "").trim()}</strong>}
                  right={<em>{(cert.date || "").trim()}</em>}
                />
                {(cert.issuer || "").trim() ? (
                  <div style={{ fontSize: "10pt", color: "#333" }}>{cert.issuer}</div>
                ) : null}
                {cert.credential_id?.trim() ? (
                    <div style={{ fontSize: "9pt", color: "#555" }}>Credential ID: {cert.credential_id}</div>
                ) : null}
              </div>
            ))}
          </div>
        </Section>
      ) : null}

      <AdditionalResumeSections resume={r} Section={Section} />
    </div>
  );
}

function HorizontalRule() {
  return <hr style={{ border: "none", borderTop: "1.5px solid #000", margin: "6px 0" }} />;
}

function Section({ title, children }) {
  return (
    <section style={{ marginTop: "12px" }}>
      <div style={{
        fontSize: "11pt",
        fontWeight: "bold",
        textTransform: "uppercase",
        letterSpacing: "1.5px",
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

function RowLeftRight({ left, right, muted = false }) {
  const rightContent = typeof right === "string" ? right.trim() : right;

  return (
    <div style={{
      display: "flex",
      justifyContent: "space-between",
      alignItems: "baseline",
      gap: "16px",
      fontSize: "10.5pt",
      lineHeight: "1.35",
    }}>
      <div>{left}</div>
      <div style={{ textAlign: "right", flexShrink: 0 }}>{rightContent}</div>
    </div>
  );
}