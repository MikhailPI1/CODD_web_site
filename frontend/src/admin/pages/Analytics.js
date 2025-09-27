import React, { useState, useEffect } from "react";

const Analytics = () => {
  const [availableTables, setAvailableTables] = useState([]);
  const [selectedTables, setSelectedTables] = useState([]);
  const [selectedFiles, setSelectedFiles] = useState([]);
  const [uploadedFiles, setUploadedFiles] = useState([]);
  const [pivotResult, setPivotResult] = useState(null);
  const [activeTab, setActiveTab] = useState("tables");
  const [xAxis, setXAxis] = useState("");
  const [yAxis, setYAxis] = useState("");
  const [metrics, setMetrics] = useState("");
  const [loading, setLoading] = useState(false);

  // 1. Загружаем доступные таблицы из API
  useEffect(() => {
    fetch("/admin/data/analytics/available-templates")
      .then((res) => res.json())
      .then((data) => {
        const tables = data.templates.flatMap((t) =>
          t.available_registries.map((r) => ({
            id: r.registry_id,
            name: r.display_name,
            template_id: t.template_id,
            fields: t.fields_db,
          }))
        );
        setAvailableTables(tables);
      })
      .catch(console.error);
  }, []);

  // 2. Обработка выбора файлов через input
  const handleFileUpload = (e) => {
    const files = Array.from(e.target.files);
    setUploadedFiles(files);
  };

  // 3. Отправка данных для pivot анализа
  const handlePivotAnalysis = async () => {
    if (!xAxis || !yAxis || !metrics) {
      alert("Укажите ось X, ось Y и метрики");
      return;
    }

    const formData = new FormData();
    selectedTables.forEach((id) => formData.append("registry_ids", id));
    uploadedFiles.forEach((file) => formData.append("files", file));
    formData.append("x_axis", xAxis);
    formData.append("y_axis", yAxis);
    formData.append("metrics", JSON.stringify(metrics.split(",")));
    formData.append("show_totals", "true");

    setLoading(true);
    try {
      const res = await fetch("/admin/data/analytics/pivot", {
        method: "POST",
        body: formData,
      });
      if (!res.ok) throw new Error("Ошибка при анализе");
      const data = await res.json();
      setPivotResult(data);
    } catch (err) {
      console.error(err);
      alert("Не удалось создать pivot-анализ");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="admin-page">
      <div className="page-header">
        <h1>Платформа аналитики</h1>
      </div>

      <div className="analytics-grid">
        {/* Левая панель */}
        <div className="analytics-sidebar">
          <div className="data-sources-tabs">
            <button
              className={`tab-button ${activeTab === "tables" ? "active" : ""}`}
              onClick={() => setActiveTab("tables")}
            >
              📊 Таблицы БД
            </button>
            <button
              className={`tab-button ${activeTab === "files" ? "active" : ""}`}
              onClick={() => setActiveTab("files")}
            >
              📁 Файлы
            </button>
          </div>

          {activeTab === "tables" && (
            <div className="tables-section">
              <h3>Таблицы базы данных</h3>
              {availableTables.map((table) => (
                <div key={table.id} className="data-item">
                  <input
                    type="checkbox"
                    checked={selectedTables.includes(table.id)}
                    onChange={(e) => {
                      if (e.target.checked) {
                        setSelectedTables([...selectedTables, table.id]);
                      } else {
                        setSelectedTables(selectedTables.filter((id) => id !== table.id));
                      }
                    }}
                  />
                  <span>{table.name}</span>
                  <small>{table.fields.length} колонок</small>
                </div>
              ))}
            </div>
          )}

          {activeTab === "files" && (
            <div className="files-section">
              <h3>Загрузить файлы для анализа</h3>
              <input type="file" multiple onChange={handleFileUpload} />
              <div>
                {uploadedFiles.map((f, i) => (
                  <span key={i} className="selected-tag">
                    📁 {f.name}
                  </span>
                ))}
              </div>
            </div>
          )}

          <div className="pivot-config">
            <h4>Настройки Pivot Table</h4>
            <input
              placeholder="Ось X"
              value={xAxis}
              onChange={(e) => setXAxis(e.target.value)}
            />
            <input
              placeholder="Ось Y"
              value={yAxis}
              onChange={(e) => setYAxis(e.target.value)}
            />
            <input
              placeholder="Метрики через запятую"
              value={metrics}
              onChange={(e) => setMetrics(e.target.value)}
            />
            <button className="btn btn-primary" onClick={handlePivotAnalysis} disabled={loading}>
              {loading ? "Анализ..." : "Создать Pivot"}
            </button>
          </div>
        </div>

        {/* Основная панель */}
        <div className="analytics-main">
          <div className="data-visualization">
            <h3>Результаты анализа</h3>
            {pivotResult ? (
              <pre style={{ maxHeight: "400px", overflow: "auto" }}>
                {JSON.stringify(pivotResult, null, 2)}
              </pre>
            ) : (
              <p>Выберите таблицы и/или загрузите файлы для анализа</p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default Analytics;
