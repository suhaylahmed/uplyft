import AtsClassic from "./ats_classic/AtsClassic.jsx";
import MitStyle from "./mit_style/MitStyle.jsx";
import StanfordStyle from "./stanford_style/StanfordStyle.jsx";
import DataScienceTech from "./data_science_tech/DataScienceTech.jsx";
import BusinessCV from "./business_cv/BusinessCV.jsx";
import ModernSidebar from "./modern_sidebar/ModernSidebar.jsx";
import ElegantTemplate from "./elegant/ElegantTemplate.jsx";
import SweTemplate from "./swe_template/SweTemplate.jsx";

export const TEMPLATES = {
  ats_classic: {
    id: "ats_classic",
    name: "ATS Classic",
    tags: ["ats", "1-column", "classic", "serif"],
    recommended_for: ["Tech", "Finance", "General"],
    preview_color: "#1a1a1a",
    component: AtsClassic,
  },
  mit_style: {
    id: "mit_style",
    name: "MIT Style",
    tags: ["academic", "1-column", "serif", "latex"],
    recommended_for: ["Academic", "Research", "Engineering"],
    preview_color: "#374151",
    component: MitStyle,
  },
  stanford_style: {
    id: "stanford_style",
    name: "Stanford Style",
    tags: ["academic", "1-column", "cardinal"],
    recommended_for: ["Tech", "Startups", "Engineering"],
    preview_color: "#8C1515",
    component: StanfordStyle,
  },
  data_science_tech: {
    id: "data_science_tech",
    name: "Data Science / Tech",
    tags: ["tech", "data-science", "1-column", "serif"],
    recommended_for: ["Data Science", "ML/AI", "Analytics"],
    preview_color: "#003d60",
    component: DataScienceTech,
  },
  business_cv: {
    id: "business_cv",
    name: "Business CV",
    tags: ["business", "professional", "1-column"],
    recommended_for: ["Business", "Consulting", "Marketing"],
    preview_color: "#4B0082",
    component: BusinessCV,
  },
  modern_sidebar: {
    id: "modern_sidebar",
    name: "Modern Sidebar",
    tags: ["modern", "2-column", "sidebar", "creative"],
    recommended_for: ["Design", "Product", "Creative"],
    preview_color: "#0a1628",
    component: ModernSidebar,
  },
  elegant: {
    id: "elegant",
    name: "Elegant",
    tags: ["elegant", "1-column", "serif", "academic"],
    recommended_for: ["Academic", "Legal", "Executive"],
    preview_color: "#0056b3",
    component: ElegantTemplate,
  },
  swe_template: {
    id: "swe_template",
    name: "SWE Classic",
    tags: ["swe", "1-column", "sans-serif", "minimal"],
    recommended_for: ["Software Engineering", "Tech", "Startups"],
    preview_color: "#111827",
    component: SweTemplate,
  },
};

export const TEMPLATE_LIST = Object.values(TEMPLATES);