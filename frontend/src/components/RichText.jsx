import React from "react";
import { useApp } from "../contexts/AppContext";

// Renders an i18n text value as sanitized HTML (supports admin formatting:
// bold, italic, underline, size, color, lists, links, alignment).
export default function RichText({ k, fallback = "", as: Tag = "span", className, ...rest }) {
  const { tHtml } = useApp();
  return <Tag className={className} dangerouslySetInnerHTML={{ __html: tHtml(k, fallback) }} {...rest} />;
}
