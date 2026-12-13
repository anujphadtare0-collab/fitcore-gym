import React from "react";

const paths = {
  edit: <><path d="M12 20h9" /><path d="m16.5 3.5 4 4L8 20l-5 1 1-5Z" /></>,
  delete: <><path d="M3 6h18" /><path d="M8 6V4h8v2" /><path d="m5 6 1 15h12l1-15" /><path d="M10 11v6M14 11v6" /></>,
  plan: <><rect x="4" y="5" width="16" height="16" rx="2" /><path d="M8 3v4M16 3v4M4 10h16M8 14h3M8 17h7" /></>,
  view: <><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z" /><circle cx="12" cy="12" r="3" /></>,
  payment: <><rect x="2" y="5" width="20" height="14" rx="2" /><path d="M2 10h20M6 15h4" /></>,
  read: <><path d="m5 12 4 4L19 6" /><circle cx="12" cy="12" r="10" /></>,
  reply: <><path d="m9 17-5-5 5-5" /><path d="M4 12h9a7 7 0 0 1 7 7" /></>,
};

export function AdminActionButton({ action, label, onClick, disabled = false }) {
  return <button
    type="button"
    className={`admin-action-button admin-action-${action}`}
    title={label}
    aria-label={label}
    onClick={onClick}
    disabled={disabled}
  ><svg viewBox="0 0 24 24" aria-hidden="true">{paths[action] || paths.view}</svg></button>;
}
