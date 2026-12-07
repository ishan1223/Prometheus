import { HTMLAttributes } from "react";

export function Card({ className = "", children, ...props }: HTMLAttributes<HTMLDivElement>) {
  return (
    <div className={`panel p-6 ${className}`} {...props}>
      {children}
    </div>
  );
}
