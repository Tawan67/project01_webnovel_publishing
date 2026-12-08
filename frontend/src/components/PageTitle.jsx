const SIZES = { md: "text-2xl", lg: "text-3xl" };

/** Main heading of a page (h1 by default). Change the look of every page title here. */
export default function PageTitle({ as: Heading = "h1", size = "md", className = "", children, ...props }) {
  return (
    <Heading className={`${SIZES[size]} font-display font-bold text-fg ${className}`} {...props}>
      {children}
    </Heading>
  );
}
