import { useMemo, useState } from "react";
import { PageHeader } from "@/components/layout/PageHeader";
import { LoadingState } from "@/components/common/LoadingState";
import { ErrorState } from "@/components/common/ErrorState";
import { PropertyCard } from "@/components/properties/PropertyCard";
import { PropertyDetails } from "@/components/properties/PropertyDetails";
import { PropertySearch } from "@/components/properties/PropertySearch";
import { BrochureSearch } from "@/components/properties/BrochureSearch";
import { useProjects } from "@/hooks/useProjects";

export function PropertiesPage() {
  const { data: projects = [], isLoading, error, refetch } = useProjects();
  const [filter, setFilter] = useState("");
  const [selectedProject, setSelectedProject] = useState<string | null>(null);

  const filtered = useMemo(() => {
    const q = filter.trim().toLowerCase();
    if (!q) return projects;
    return projects.filter(
      (p) =>
        p.project_name.toLowerCase().includes(q) ||
        p.location.toLowerCase().includes(q) ||
        p.configurations.toLowerCase().includes(q)
    );
  }, [projects, filter]);

  return (
    <div>
      <PageHeader
        title="Property Portfolio & Knowledge Base"
        subtitle="Explore UrbanNest Hyderabad projects backed by SQLite structured pricing and Qdrant brochure retrieval."
      />

      <div className="mb-6">
        <PropertySearch value={filter} onChange={setFilter} />
      </div>

      {error && (
        <div className="mb-6">
          <ErrorState message={(error as Error).message} onRetry={() => refetch()} />
        </div>
      )}

      {isLoading ? (
        <LoadingState label="Loading property portfolio..." />
      ) : (
        <div className="grid grid-cols-1 gap-5 md:grid-cols-2 xl:grid-cols-3">
          {filtered.map((p) => (
            <PropertyCard
              key={p.project_id}
              project={p}
              onSelect={(proj) => setSelectedProject(proj.project_name)}
            />
          ))}
        </div>
      )}

      <div className="mt-8">
        <BrochureSearch />
      </div>

      <PropertyDetails
        projectName={selectedProject}
        onClose={() => setSelectedProject(null)}
      />
    </div>
  );
}
