// Marca da loja: uma bigorna com fagulhas de martelada.
// As cores saem das variaveis do tema (--primary / --primary-hover), entao o
// simbolo acompanha qualquer mudanca de paleta sem ser reeditado.
// E decorativo: quem anuncia o nome e o texto ao lado, por isso aria-hidden.
export default function Logo({ className = '' }) {
  return (
    <svg
      className={className}
      viewBox="0 0 48 48"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
      focusable="false"
    >
      <g fill="var(--primary-hover, #ff8555)">
        <circle cx="32" cy="8.5" r="2.4" opacity="0.9" />
        <circle cx="39.5" cy="12" r="1.6" opacity="0.6" />
        <circle cx="25.5" cy="5" r="1.4" opacity="0.42" />
      </g>
      <path
        fill="var(--primary, #ff6b35)"
        d="M3 21 C6 19.3 9.5 17.4 13 16.5 L42 16.5 L42 23.5 L30 23.5
           C28.5 26.5 28 29 29 31.5 L39 31.5 L39 38.5 L9 38.5 L9 31.5 L19 31.5
           C20 29 19.5 26.5 18 23.5 L11 23.5 Z"
      />
    </svg>
  );
}
