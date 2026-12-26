import React from "react";
import AdditionalResumeSections from "../AdditionalResumeSections.jsx";
import { visibleCertifications } from "../../lib/resumeBuilderData.js";

const clean = (arr) =>
  Array.isArray(arr) ? arr.filter((x) => (x ?? "").toString().trim()) : [];

export default function MitStyle({ resume }) {
  const r = resume || {};
  const certifications = visibleCertifications(r);
  const c = r.contact || {};

  return (
    <div style={{
      backgroundColor: "#fff",
      color: "#000",
      fontFamily: "'Computer Modern', 'CMU Serif', 'Latin Modern Roman', 'Georgia', serif",
      padding: "36px 48px",
      maxWidth: "850px",
      margin: "0 auto",
      fontSize: "10.5pt",
      lineHeight: "1.25",
    }}>
      {/* Header — MIT resumes: centered name, contact below */}
      <div style={{ textAlign: "center", marginBottom: "2px" }}>
        <h1 style={{
          fontSize: "24pt",
          fontWeight: "bold",
          margin: "0 0 4px 0",
          fontFamily: "'Computer Modern', 'CMU Serif', 'Latin Modern Roman', 'Georgia', serif",
        }}>
          {(c.name || "").trim() || "Your Name"}
        </h1>
        <div style={{
          fontSize: "10pt",
          color: "#333",
        }}>
          {[
            c.email,
            c.phone,
            c.website,
            c.linkedin,
            c.location,
          ].filter((x) => (x ?? "").toString().trim()).join("  ·  ") || "email  ·  phone  ·  linkedin  ·  location"}
        </div>
      </div>

      {/* Education — MIT puts education first */}
      {clean(r.education).length ? (
        <MITSection title="Education">
          <div>
            {clean(r.education).map((e, i) => (
              <div key={i} style={{ marginBottom: i < r.education.length - 1 ? "6px" : 0 }}>
                <Row
                  left={<strong>{(e.institution || "").trim()}</strong>}
                  right={(e.dates || "").trim()}
                  bold
                />
                <Row
                  left={<em>{(e.degree || "").trim()}{(e.gpa || "").trim() ? ` — GPA: ${e.gpa}` : ""}</em>}
                  right=""
                />
                {clean(e.details).length ? (
                  <ul style={{
                    margin: "2px 0 0 0",
                    paddingLeft: "18px",
                    listStyleType: "disc",
                  }}>
                    {clean(e.details).map((d, j) => (
                      <li key={j} style={{ fontSize: "10pt", lineHeight: "1.35" }}>{d}</li>
                    ))}
                  </ul>
                ) : null}
              </div>
            ))}
          </div>
        </MITSection>
      ) : null}

      {/* Experience */}
      {clean(r.experience).length ? (
        <MITSection title="Experience">
          <div>
            {clean(r.experience).map((job, i) => (
              <div key={i} style={{ marginBottom: i < r.experience.length - 1 ? "8px" : 0 }}>
                <Row
                  left={<strong>{(job.company || "").trim()}</strong>}
                  right={(job.dates || "").trim()}
                  bold
                />
                <Row
                  left={<em>{(job.role || "").trim()}</em>}
                  right={<em>{(job.location || "").trim()}</em>}
                />
                {clean(job.bullets).length ? (
                  <ul style={{
                    margin: "2px 0 0 0",
                    paddingLeft: "18px",
                    listStyleType: "disc",
                  }}>
                    {clean(job.bullets).map((b, j) => (
                      <li key={j} style={{ fontSize: "10pt", lineHeight: "1.4", marginBottom: "1px" }}>{b}</li>
                    ))}
                  </ul>
                ) : null}
              </div>
            ))}
          </div>
        </MITSection>
      ) : null}

      {/* Projects */}
      {clean(r.projects).length ? (
        <MITSection title="Projects">
          <div>
            {clean(r.projects).map((p, i) => (
              <div key={i} style={{ marginBottom: i < r.projects.length - 1 ? "8px" : 0 }}>
                <Row
                  left={<><strong>{(p.name || "").trim()}</strong>{(p.technologies || "").trim() ? <span style={{ fontWeight: "normal" }}> — <em>{p.technologies}</em></span> : null}</>}
                  right=""
                  bold
                />
                {(p.description || "").trim() ? (
                  <p style={{ fontSize: "10pt", lineHeight: "1.35", margin: "2px 0 0 0", whiteSpace: "pre-wrap" }}>
                    {p.description}
                  </p>
                ) : null}
                {clean(p.bullets).length ? (
                  <ul style={{
                    margin: "2px 0 0 0",
                    paddingLeft: "18px",
                    listStyleType: "disc",
                  }}>
                    {clean(p.bullets).map((b, j) => (
                      <li key={j} style={{ fontSize: "10pt", lineHeight: "1.4", marginBottom: "1px" }}>{b}</li>
                    ))}
                  </ul>
                ) : null}
              </div>
            ))}
          </div>
        </MITSection>
      ) : null}

      {/* Skills */}
      {clean(r.skills).length ? (
        <MITSection title="Skills">
          <div>
            {clean(r.skills).map((s, i) => (
              <div key={i} style={{ fontSize: "10pt", lineHeight: "1.4", marginBottom: "1px" }}>
                <strong>{(s.category || "").trim()}:</strong>{" "}
                {clean(s.items).join(", ")}
              </div>
            ))}
          </div>
        </MITSection>
      ) : null}

      {/* Certifications */}
      {certifications.length ? (
        <MITSection title="Certifications">
          <div>
            {certifications.map((cert, i) => (
              <div key={i} style={{ marginBottom: i < certifications.length - 1 ? "4px" : 0 }}>
                <Row
                  left={<strong>{(cert.name || "").trim()}</strong>}
                  right={(cert.date || "").trim()}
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
        </MITSection>
      ) : null}

      <AdditionalResumeSections resume={r} Section={MITSection} />

      {/* Summary — at the bottom for MIT style */}
      {(r.summary || "").trim() ? (
        <MITSection title="Summary">
          <p style={{ fontSize: "10pt", lineHeight: "1.4", margin: 0, whiteSpace: "pre-wrap" }}>
            {r.summary}
          </p>
        </MITSection>
      ) : null}
    </div>
  );
}

function MITSection({ title, children }) {
  return (
    <section style={{ marginTop: "10px" }}>
      <div style={{
        display: "flex",
        alignItems: "baseline",
        gap: "8px",
        marginBottom: "4px",
      }}>
        <div style={{
          fontSize: "11pt",
          fontWeight: "bold",
          textTransform: "uppercase",
          letterSpacing: "0.5px",
          flexShrink: 0,
        }}>
          {title}
        </div>
        <div style={{
          flex: 1,
          height: "1px",
          backgroundColor: "#000",
        }} />
      </div>
      {children}
    </section>
  );
}

function Row({ left, right, bold = false }) {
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