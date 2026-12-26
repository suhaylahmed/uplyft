import React from "react";
import AdditionalResumeSections from "../AdditionalResumeSections.jsx";
import { visibleCertifications } from "../../lib/resumeBuilderData.js";

const clean = (arr) =>
  Array.isArray(arr) ? arr.filter((x) => (x ?? "").toString().trim()) : [];

export default function StanfordStyle({ resume }) {
  const r = resume || {};
  const certifications = visibleCertifications(r);
  const c = r.contact || {};

  return (
    <div style={{
      backgroundColor: "#fff",
      color: "#1a1a1a",
      fontFamily: "'Palatino Linotype', 'Palatino', 'Book Antiqua', 'Georgia', serif",
      padding: "36px 48px",
      maxWidth: "850px",
      margin: "0 auto",
      fontSize: "10.5pt",
      lineHeight: "1.3",
    }}>
      {/* Header — Stanford: centered name with contact on same line */}
      <div style={{ textAlign: "center", marginBottom: "6px" }}>
        <h1 style={{
          fontSize: "20pt",
          fontWeight: "bold",
          margin: "0 0 4px 0",
          color: "#8C1515", /* Stanford Cardinal red */
          letterSpacing: "0.5px",
        }}>
          {(c.name || "").trim() || "Your Name"}
        </h1>
        <div style={{
          fontSize: "9.5pt",
          color: "#444",
          lineHeight: "1.4",
        }}>
          {[
            c.email,
            c.phone,
            c.linkedin,
            c.website,
            c.location,
          ].filter((x) => (x ?? "").toString().trim()).join("  •  ") || "email  •  phone  •  linkedin  •  location"}
        </div>
      </div>

      {/* Horizontal divider */}
      <hr style={{ border: "none", borderTop: "2px solid #8C1515", margin: "4px 0 8px 0" }} />

      {/* Education — Stanford format puts education first */}
      {clean(r.education).length ? (
        <StanfordSection title="EDUCATION">
          <div>
            {clean(r.education).map((e, i) => (
              <div key={i} style={{ marginBottom: i < r.education.length - 1 ? "8px" : 0 }}>
                <FlexRow
                  left={<strong>{(e.institution || "").trim()}</strong>}
                  right={<span>{(e.dates || "").trim()}</span>}
                />
                <FlexRow
                  left={<em>{(e.degree || "").trim()}</em>}
                  right={(e.gpa || "").trim() ? <span>GPA: {e.gpa}</span> : ""}
                />
                {clean(e.details).length ? (
                  <ul style={{
                    margin: "3px 0 0 0",
                    paddingLeft: "18px",
                    listStyleType: "disc",
                  }}>
                    {clean(e.details).map((d, j) => (
                      <li key={j} style={{ fontSize: "10pt", lineHeight: "1.4" }}>{d}</li>
                    ))}
                  </ul>
                ) : null}
              </div>
            ))}
          </div>
        </StanfordSection>
      ) : null}

      {/* Experience */}
      {clean(r.experience).length ? (
        <StanfordSection title="EXPERIENCE">
          <div>
            {clean(r.experience).map((job, i) => (
              <div key={i} style={{ marginBottom: i < r.experience.length - 1 ? "10px" : 0 }}>
                <FlexRow
                  left={<strong>{(job.role || "").trim()}</strong>}
                  right={<span>{(job.dates || "").trim()}</span>}
                />
                <FlexRow
                  left={<em>{(job.company || "").trim()}</em>}
                  right={<em>{(job.location || "").trim()}</em>}
                />
                {clean(job.bullets).length ? (
                  <ul style={{
                    margin: "3px 0 0 0",
                    paddingLeft: "18px",
                    listStyleType: "disc",
                  }}>
                    {clean(job.bullets).map((b, j) => (
                      <li key={j} style={{ fontSize: "10pt", lineHeight: "1.45", marginBottom: "1px" }}>{b}</li>
                    ))}
                  </ul>
                ) : null}
              </div>
            ))}
          </div>
        </StanfordSection>
      ) : null}

      {/* Projects */}
      {clean(r.projects).length ? (
        <StanfordSection title="PROJECTS">
          <div>
            {clean(r.projects).map((p, i) => (
              <div key={i} style={{ marginBottom: i < r.projects.length - 1 ? "10px" : 0 }}>
                <FlexRow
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
                    paddingLeft: "18px",
                    listStyleType: "disc",
                  }}>
                    {clean(p.bullets).map((b, j) => (
                      <li key={j} style={{ fontSize: "10pt", lineHeight: "1.45", marginBottom: "1px" }}>{b}</li>
                    ))}
                  </ul>
                ) : null}
              </div>
            ))}
          </div>
        </StanfordSection>
      ) : null}

      {/* Skills */}
      {clean(r.skills).length ? (
        <StanfordSection title="SKILLS">
          <div>
            {clean(r.skills).map((s, i) => (
              <div key={i} style={{ fontSize: "10pt", lineHeight: "1.4", marginBottom: "2px" }}>
                <strong>{(s.category || "").trim()}:</strong>{" "}
                {clean(s.items).join(", ")}
              </div>
            ))}
          </div>
        </StanfordSection>
      ) : null}

      {/* Certifications */}
      {certifications.length ? (
        <StanfordSection title="CERTIFICATIONS">
          <div>
            {certifications.map((cert, i) => (
              <div key={i} style={{ marginBottom: i < certifications.length - 1 ? "5px" : 0 }}>
                <FlexRow
                  left={<strong>{(cert.name || "").trim()}</strong>}
                  right={<span>{(cert.date || "").trim()}</span>}
                />
                {(cert.issuer || "").trim() ? (
                  <div style={{ fontSize: "10pt", color: "#555" }}>{cert.issuer}</div>
                ) : null}
                {cert.credential_id?.trim() ? (
                  <div style={{ fontSize: "9pt", color: "#555" }}>Credential ID: {cert.credential_id}</div>
                ) : null}
              </div>
            ))}
          </div>
        </StanfordSection>
      ) : null}

      <AdditionalResumeSections resume={r} Section={StanfordSection} />

      {/* Summary */}
      {(r.summary || "").trim() ? (
        <StanfordSection title="SUMMARY">
          <p style={{ fontSize: "10pt", lineHeight: "1.45", margin: 0, whiteSpace: "pre-wrap" }}>
            {r.summary}
          </p>
        </StanfordSection>
      ) : null}
    </div>
  );
}

function StanfordSection({ title, children }) {
  return (
    <section style={{ marginTop: "12px" }}>
      <div style={{
        fontSize: "11pt",
        fontWeight: "bold",
        textTransform: "uppercase",
        letterSpacing: "1.8px",
        color: "#8C1515",
        borderBottom: "1.5px solid #8C1515",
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