import React, { useEffect } from "react";

export function AdminPagination({ count, page, pageSize = 10, onPageChange }) {
  const pageCount = Math.ceil(count / pageSize);
  useEffect(() => { if (pageCount > 0 && page > pageCount) onPageChange(pageCount); }, [page, pageCount, onPageChange]);
  if (pageCount < 2) return null;
  const start = Math.max(1, Math.min(page - 2, pageCount - 4));
  const pages = Array.from({ length: Math.min(5, pageCount) }, (_, index) => start + index);
  return <nav className="admin-pagination" aria-label="Table pages">
    <span>{(page - 1) * pageSize + 1}–{Math.min(page * pageSize, count)} of {count}</span>
    <div>
      <button type="button" aria-label="Previous page" disabled={page <= 1} onClick={() => onPageChange(page - 1)}>‹</button>
      {pages.map(value => <button type="button" key={value} aria-label={`Page ${value}`} aria-current={value === page ? "page" : undefined} className={value === page ? "active" : ""} onClick={() => onPageChange(value)}>{value}</button>)}
      <button type="button" aria-label="Next page" disabled={page >= pageCount} onClick={() => onPageChange(page + 1)}>›</button>
    </div>
  </nav>;
}
