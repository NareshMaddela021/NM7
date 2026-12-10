// A page's <main> on the public pages; inside the customer dashboard a plain <div>, since MeLayout's AppShell already
// is the <main> (PR G: the job search, the job page and the builder are shown in both places, lib/dashPaths.js).
import { forwardRef } from 'react';
import { useInDash } from '../lib/dashPaths';

/** id: the <main>'s id ('main', the skip link's target, unless null). */
const PageMain = forwardRef(function PageMain({ id = 'main', children, ...rest }, ref) {
  const dash = useInDash();
  if (dash) return <div ref={ref} data-in-dash="true" {...rest}>{children}</div>;
  return <main ref={ref} id={id || undefined} {...rest}>{children}</main>;
});

export default PageMain;
