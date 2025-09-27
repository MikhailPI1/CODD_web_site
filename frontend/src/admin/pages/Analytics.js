import React, { useState, useEffect } from 'react';
import { Chart as ChartJS, CategoryScale, LinearScale, BarElement, Title, Tooltip, Legend, PointElement, LineElement } from 'chart.js';
import { Bar, Line, Doughnut } from 'react-chartjs-2';

ChartJS.register(
  CategoryScale,
  LinearScale,
  BarElement,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend
);

const Analytics = () => {
  const [selectedTables, setSelectedTables] = useState([]);
  const [selectedFiles, setSelectedFiles] = useState([]);
  const [activeTab, setActiveTab] = useState('tables');
  const [registries, setRegistries] = useState([]);
  const [templates, setTemplates] = useState([]);
  const [loading, setLoading] = useState(false);
  const [analyticsData, setAnalyticsData] = useState(null);
  const [pivotConfig, setPivotConfig] = useState({
    x_axis: '',
    y_axis: '',
    metrics: [],
    show_totals: true
  });
  const [availableColumns, setAvailableColumns] = useState([]);

  const token = localStorage.getItem('access_token');

  // Загружаем данные при инициализации
  useEffect(() => {
    fetchRegistries();
    fetchTemplates();
  }, []);

  const fetchRegistries = async () => {
    try {
      const response = await fetch('http://localhost:8000/admin/data/registries', {
        headers: { Authorization: `Bearer ${token}` }
      });
      const data = await response.json();
      setRegistries(data.registries || []);
    } catch (error) {
      console.error('Ошибка при загрузке таблиц:', error);
    }
  };

  const fetchTemplates = async () => {
    try {
      const response = await fetch('http://localhost:8000/admin/data/templates', {
        headers: { Authorization: `Bearer ${token}` }
      });
      const data = await response.json();
      setTemplates(data.templates || []);
    } catch (error) {
      console.error('Ошибка при загрузке шаблонов:', error);
    }
  };

  // Получаем данные из выбранных таблиц для анализа
  const fetchTableData = async (registryId) => {
    try {
      const response = await fetch(`http://localhost:8000/admin/data/registry/${registryId}/data?limit=1000`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      return await response.json();
    } catch (error) {
      console.error('Ошибка при загрузке данных таблицы:', error);
      return null;
    }
  };

  // Анализ данных из выбранных источников
  const analyzeSelectedData = async () => {
    if (selectedTables.length === 0) return;

    setLoading(true);
    try {
      const allData = [];
      const allColumns = new Set();

      // Загружаем данные из всех выбранных таблиц
      for (const registryId of selectedTables) {
        const tableData = await fetchTableData(registryId);
        if (tableData && tableData.data) {
          allData.push({
            registry_id: registryId,
            display_name: tableData.display_name,
            fields: tableData.fields,
            data: tableData.data
          });
          
          // Собираем все доступные колонки
          tableData.fields.forEach(field => allColumns.add(field));
        }
      }

      setAvailableColumns([...allColumns]);
      
      // Создаем базовую статистику
      const basicStats = generateBasicStatistics(allData);
      setAnalyticsData(basicStats);

    } catch (error) {
      console.error('Ошибка при анализе данных:', error);
    } finally {
      setLoading(false);
    }
  };

  // Генерация базовой статистики
  const generateBasicStatistics = (dataArray) => {
    const combinedData = [];
    const sourceStats = {};

    dataArray.forEach(source => {
      sourceStats[source.display_name] = {
        records_count: source.data.length,
        fields_count: source.fields.length
      };
      combinedData.push(...source.data);
    });

    return {
      sources: sourceStats,
      total_records: combinedData.length,
      combined_data: combinedData
    };
  };

  // Создание сводной таблицы через API
  const createPivotAnalysis = async () => {
    if (!pivotConfig.x_axis || !pivotConfig.y_axis || pivotConfig.metrics.length === 0) {
      alert('Пожалуйста, выберите оси и метрики для анализа');
      return;
    }

    setLoading(true);
    try {
      const formData = new FormData();
      formData.append('registry_ids', JSON.stringify(selectedTables));
      formData.append('x_axis', pivotConfig.x_axis);
      formData.append('y_axis', pivotConfig.y_axis);
      formData.append('metrics', JSON.stringify(pivotConfig.metrics));
      formData.append('show_totals', pivotConfig.show_totals);

      const response = await fetch('http://localhost:8000/admin/data/analytics/pivot', {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
        body: formData
      });

      const result = await response.json();
      setAnalyticsData(result);

    } catch (error) {
      console.error('Ошибка при создании сводной таблицы:', error);
      alert('Ошибка при создании сводной таблицы');
    } finally {
      setLoading(false);
    }
  };

  // Генерация графиков на основе аналитических данных
  const generateCharts = () => {
    if (!analyticsData) return null;

    const charts = [];

    // График по источникам данных
    if (analyticsData.sources) {
      const sourceLabels = Object.keys(analyticsData.sources);
      const sourceCounts = sourceLabels.map(label => analyticsData.sources[label].records_count);

      charts.push(
        <div key="sources-chart" className="chart-container">
          <h4>Количество записей по источникам</h4>
          <Bar
            data={{
              labels: sourceLabels,
              datasets: [{
                label: 'Количество записей',
                data: sourceCounts,
                backgroundColor: 'rgba(98, 167, 68, 0.6)',
                borderColor: 'rgba(98, 167, 68, 1)',
                borderWidth: 1
              }]
            }}
            options={{
              responsive: true,
              plugins: {
                legend: { position: 'top' },
                title: { display: false }
              }
            }}
          />
        </div>
      );
    }

    // Сводная таблица
    if (analyticsData.pivot_table) {
      charts.push(
        <div key="pivot-table" className="pivot-table-container">
          <h4>Сводная таблица: {analyticsData.pivot_table.y_axis} × {analyticsData.pivot_table.x_axis}</h4>
          <div className="pivot-table-wrapper">
            <table className="pivot-table">
              <thead>
                <tr>
                  <th>{analyticsData.pivot_table.y_axis}</th>
                  {Object.keys(Object.values(analyticsData.pivot_table.data)[0] || {}).map(col => (
                    <th key={col}>{col}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {Object.entries(analyticsData.pivot_table.data).map(([rowKey, rowData]) => (
                  <tr key={rowKey}>
                    <td><strong>{rowKey}</strong></td>
                    {Object.values(rowData).map((value, idx) => (
                      <td key={idx}>{typeof value === 'number' ? value.toFixed(2) : value}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      );
    }

    return charts;
  };

  return (
    <div className="admin-page">
      <div className="page-header">
        <h1>Платформа аналитики</h1>
        <div className="header-actions">
          <button className="btn btn-primary" onClick={analyzeSelectedData} disabled={selectedTables.length === 0}>
            Анализировать выбранное
          </button>
          <button className="btn btn-success" onClick={createPivotAnalysis} disabled={selectedTables.length === 0}>
            Создать сводную таблицу
          </button>
        </div>
      </div>

      <div className="analytics-grid">
        {/* Левая панель - источники данных */}
        <div className="analytics-sidebar">
          <div className="data-sources-tabs">
            <button 
              className={`tab-button ${activeTab === 'tables' ? 'active' : ''}`}
              onClick={() => setActiveTab('tables')}
            >
              📊 Таблицы БД
            </button>
            <button 
              className={`tab-button ${activeTab === 'files' ? 'active' : ''}`}
              onClick={() => setActiveTab('files')}
            >
              📁 Файлы
            </button>
          </div>

          {activeTab === 'tables' && (
            <div className="tables-section">
              <h3>Таблицы данных</h3>
              {registries.map(registry => (
                <div key={registry.id} className="data-item">
                  <input 
                    type="checkbox"
                    checked={selectedTables.includes(registry.id)}
                    onChange={(e) => {
                      if (e.target.checked) {
                        setSelectedTables([...selectedTables, registry.id]);
                      } else {
                        setSelectedTables(selectedTables.filter(id => id !== registry.id));
                      }
                    }}
                  />
                  <span>{registry.display_name}</span>
                  <small>{registry.template_name}</small>
                  {registry.is_public && <span className="public-badge">Публичная</span>}
                </div>
              ))}
            </div>
          )}

          {/* Конфигурация сводной таблицы */}
          {availableColumns.length > 0 && (
            <div className="pivot-config-section">
              <h3>Настройки сводной таблицы</h3>
              
              <div className="config-group">
                <label>Ось Y (строки):</label>
                <select 
                  value={pivotConfig.y_axis} 
                  onChange={(e) => setPivotConfig({...pivotConfig, y_axis: e.target.value})}
                >
                  <option value="">Выберите поле</option>
                  {availableColumns.map(col => (
                    <option key={col} value={col}>{col}</option>
                  ))}
                </select>
              </div>

              <div className="config-group">
                <label>Ось X (колонки):</label>
                <select 
                  value={pivotConfig.x_axis} 
                  onChange={(e) => setPivotConfig({...pivotConfig, x_axis: e.target.value})}
                >
                  <option value="">Выберите поле</option>
                  {availableColumns.map(col => (
                    <option key={col} value={col}>{col}</option>
                  ))}
                </select>
              </div>

              <div className="config-group">
                <label>Метрики:</label>
                {availableColumns.map(col => (
                  <div key={col} className="metric-checkbox">
                    <input
                      type="checkbox"
                      checked={pivotConfig.metrics.includes(col)}
                      onChange={(e) => {
                        if (e.target.checked) {
                          setPivotConfig({
                            ...pivotConfig,
                            metrics: [...pivotConfig.metrics, col]
                          });
                        } else {
                          setPivotConfig({
                            ...pivotConfig,
                            metrics: pivotConfig.metrics.filter(m => m !== col)
                          });
                        }
                      }}
                    />
                    <span>{col}</span>
                  </div>
                ))}
              </div>

              <div className="config-group">
                <label>
                  <input
                    type="checkbox"
                    checked={pivotConfig.show_totals}
                    onChange={(e) => setPivotConfig({...pivotConfig, show_totals: e.target.checked})}
                  />
                  Показать итоги
                </label>
              </div>
            </div>
          )}
        </div>

        {/* Основная область - визуализация */}
        <div className="analytics-main">
          {loading ? (
            <div className="loading-spinner">
              <div className="spinner"></div>
              <p>Обработка данных...</p>
            </div>
          ) : (
            <div className="data-visualization">
              <h3>Результаты анализа</h3>
              
              {selectedTables.length > 0 ? (
                <div>
                  <div className="selected-items">
                    <h4>Выбранные источники:</h4>
                    {selectedTables.map(id => {
                      const registry = registries.find(r => r.id === id);
                      return registry ? (
                        <span key={id} className="selected-tag">
                          📊 {registry.display_name}
                        </span>
                      ) : null;
                    })}
                  </div>

                  <div className="charts-container">
                    {generateCharts()}
                  </div>

                  {analyticsData && analyticsData.metadata && (
                    <div className="metadata-section">
                      <h4>Статистика анализа</h4>
                      <div className="stats-grid">
                        {Object.entries(analyticsData.metadata.statistics || {}).map(([key, value]) => (
                          <div key={key} className="stat-item">
                            <span className="stat-label">{key}:</span>
                            <span className="stat-value">{value}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              ) : (
                <p>Выберите таблицы для анализа данных</p>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default Analytics;