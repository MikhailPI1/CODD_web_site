import React, { useEffect, useState } from 'react';
import Modal from '../components/Modal';
import ConfirmModal from '../components/ConfirmModal';
import FileUploader from '../components/FileUploader';

const Files = () => {
  const [activeTab, setActiveTab] = useState('documents');
  const [files, setFiles] = useState([]);
  const [dataRegistries, setDataRegistries] = useState([]);
  const [filters, setFilters] = useState({ category: '', type: '', dateFrom: '', dateTo: '' });
  const [isUploadModalOpen, setIsUploadModalOpen] = useState(false);
  const [isDataProcessModalOpen, setIsDataProcessModalOpen] = useState(false);
  const [isDeleteModalOpen, setIsDeleteModalOpen] = useState(false);
  const [fileToDelete, setFileToDelete] = useState(null);
  const [registryToDelete, setRegistryToDelete] = useState(null);
  const [loading, setLoading] = useState(false);
  const [dataProcessConfig, setDataProcessConfig] = useState({
    file: null,
    table_name: '',
    display_name: '',
    is_public: false
  });

  const token = localStorage.getItem('access_token');

  const fileTypes = {
    excel: '📊',
    pdf: '📄',
    archive: '📦',
    image: '🖼️',
    word: '📝',
    csv: '📈',
    xlsx: '📊',
    xls: '📊',
    other: '📎'
  };

  const getFileType = (filename) => {
    if (!filename) return 'other';
    const ext = filename.toLowerCase().split('.').pop();
    const typeMap = {
      'csv': 'csv',
      'xlsx': 'xlsx', 
      'xls': 'xls',
      'pdf': 'pdf',
      'doc': 'word',
      'docx': 'word',
      'zip': 'archive',
      'rar': 'archive',
      'jpg': 'image',
      'jpeg': 'image',
      'png': 'image'
    };
    return typeMap[ext] || 'other';
  };

  // Загружаем обычные файлы
  const fetchDocuments = async () => {
    setLoading(true);
    try {
      const res = await fetch('http://localhost:8000/documents/', {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (!res.ok) throw new Error('Не удалось загрузить файлы');
      const data = await res.json();
      setFiles(data.documents.map(doc => ({
        id: doc.id,
        name: doc.original_filename,
        type: getFileType(doc.original_filename),
        size: `${(doc.file_size / (1024 * 1024)).toFixed(1)} МБ`,
        date: doc.uploaded_at.split('T')[0],
        category: 'Документы',
        description: doc.description,
        isDocument: true
      })));
    } catch (err) {
      console.error('Ошибка загрузки документов:', err);
      alert('Ошибка при загрузке документов');
    } finally {
      setLoading(false);
    }
  };

  // Загружаем реестры данных
  const fetchDataRegistries = async () => {
    setLoading(true);
    try {
      const res = await fetch('http://localhost:8000/admin/data/registries', {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (!res.ok) throw new Error('Не удалось загрузить данные');
      const data = await res.json();
      setDataRegistries(data.registries.map(reg => ({
        id: reg.id,
        name: reg.display_name || reg.template_name,
        type: 'dataset',
        size: `${reg.statistics?.total_records || 0} записей`,
        date: reg.created_at?.split('T')[0] || '',
        category: reg.is_public ? 'Публичные данные' : 'Приватные данные',
        template_name: reg.template_name,
        fields: reg.fields || [],
        is_public: reg.is_public,
        isDataset: true
      })));
    } catch (err) {
      console.error('Ошибка загрузки данных:', err);
      alert('Ошибка при загрузке данных');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (activeTab === 'documents') {
      fetchDocuments();
    } else {
      fetchDataRegistries();
    }
  }, [activeTab]);

  const currentItems = activeTab === 'documents' ? files : dataRegistries;

  const filteredItems = currentItems.filter(item => 
    (!filters.category || item.category === filters.category) &&
    (!filters.type || item.type === filters.type) &&
    (!filters.dateFrom || item.date >= filters.dateFrom) &&
    (!filters.dateTo || item.date <= filters.dateTo)
  );

  // Загрузка обычного файла
  const handleDocumentUpload = async (file) => {
    const formData = new FormData();
    formData.append('file', file);

    try {
      const res = await fetch('http://localhost:8000/documents/upload', {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
        body: formData
      });
      if (!res.ok) {
        const err = await res.json();
        alert(err.detail || 'Ошибка загрузки');
        return;
      }
      await res.json();
      setIsUploadModalOpen(false);
      fetchDocuments();
      alert(`Документ "${file.name}" успешно загружен!`);
    } catch (err) {
      console.error(err);
      alert('Ошибка загрузки документа');
    }
  };

  // Обработка данных CSV/Excel
  const handleDataProcess = async () => {
    if (!dataProcessConfig.file) {
      alert('Выберите файл для обработки');
      return;
    }

    const formData = new FormData();
    formData.append('file', dataProcessConfig.file);
    formData.append('table_name', dataProcessConfig.table_name);
    formData.append('display_name', dataProcessConfig.display_name);
    formData.append('is_public', dataProcessConfig.is_public);

    try {
      setLoading(true);
      const res = await fetch('http://localhost:8000/admin/data/process-file', {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
        body: formData
      });
      
      if (!res.ok) {
        const err = await res.json();
        alert(err.detail || 'Ошибка обработки файла');
        return;
      }
      
      const result = await res.json();
      setIsDataProcessModalOpen(false);
      setDataProcessConfig({ file: null, table_name: '', display_name: '', is_public: false });
      fetchDataRegistries();
      alert(result.ru || result.message);
    } catch (err) {
      console.error(err);
      alert('Ошибка обработки файла данных');
    } finally {
      setLoading(false);
    }
  };

  // Удаление файла или данных
  const confirmDelete = async () => {
    try {
      let endpoint, item;
      
      if (fileToDelete) {
        endpoint = `http://localhost:8000/documents/${fileToDelete.id}`;
        item = fileToDelete;
      } else if (registryToDelete) {
        endpoint = `http://localhost:8000/admin/data/registry/${registryToDelete.id}`;
        item = registryToDelete;
      }

      const res = await fetch(endpoint, {
        method: 'DELETE',
        headers: { Authorization: `Bearer ${token}` }
      });
      
      if (!res.ok) throw new Error('Ошибка при удалении');
      
      if (fileToDelete) {
        setFiles(prev => prev.filter(f => f.id !== fileToDelete.id));
        setFileToDelete(null);
      } else {
        setDataRegistries(prev => prev.filter(d => d.id !== registryToDelete.id));
        setRegistryToDelete(null);
      }
      
      setIsDeleteModalOpen(false);
      alert(`"${item.name}" успешно удалён`);
    } catch (err) {
      console.error(err);
      alert('Не удалось удалить');
    }
  };

  // Скачать файл
  const handleDownload = async (item) => {
    try {
      let endpoint;
      if (item.isDocument) {
        endpoint = `http://localhost:8000/documents/download/${item.id}`;
      } else {
        endpoint = `http://localhost:8000/admin/data/registry/${item.id}/export?format=excel`;
      }

      const res = await fetch(endpoint, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (!res.ok) throw new Error('Ошибка скачивания');

      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = item.isDocument ? item.name : `${item.name}.xlsx`;
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (err) {
      console.error(err);
      alert('Не удалось скачать файл');
    }
  };

  // Просмотр данных
  const handleViewData = async (registry) => {
    try {
      const res = await fetch(`http://localhost:8000/admin/data/registry/${registry.id}/data?limit=100`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      const data = await res.json();
      
      // Создаем простое модальное окно с таблицей данных
      const newWindow = window.open('', '_blank', 'width=1000,height=600');
      newWindow.document.write(`
        <html>
          <head><title>Данные: ${registry.name}</title>
          <style>
            body { font-family: Arial, sans-serif; padding: 20px; }
            table { border-collapse: collapse; width: 100%; }
            th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
            th { background-color: #f2f2f2; }
          </style>
          </head>
          <body>
            <h2>${registry.name}</h2>
            <p>Показано ${data.data.length} из общего количества записей</p>
            <table>
              <thead><tr>${data.fields.map(field => `<th>${field}</th>`).join('')}</tr></thead>
              <tbody>
                ${data.data.map(row => 
                  `<tr>${data.fields.map(field => `<td>${row[field] || ''}</td>`).join('')}</tr>`
                ).join('')}
              </tbody>
            </table>
          </body>
        </html>
      `);
    } catch (err) {
      console.error(err);
      alert('Не удалось загрузить данные для просмотра');
    }
  };

  return (
    <div className="admin-page">
      <div className="page-header">
        <h1>Управление файлами и данными</h1>
        <div className="header-actions">
          <button className="btn btn-primary" onClick={() => setIsUploadModalOpen(true)}>
            📤 Загрузить документ
          </button>
          <button className="btn btn-success" onClick={() => setIsDataProcessModalOpen(true)}>
            📊 Обработать данные
          </button>
        </div>
      </div>

      {/* Вкладки */}
      <div className="tabs-section">
        <button 
          className={`tab-button ${activeTab === 'documents' ? 'active' : ''}`}
          onClick={() => setActiveTab('documents')}
        >
          📄 Документы
        </button>
        <button 
          className={`tab-button ${activeTab === 'datasets' ? 'active' : ''}`}
          onClick={() => setActiveTab('datasets')}
        >
          📊 Наборы данных
        </button>
      </div>

      {/* Фильтры */}
      <div className="filters-section">
        <select value={filters.category} onChange={(e) => setFilters({...filters, category: e.target.value})}>
          <option value="">Все категории</option>
          {activeTab === 'documents' ? (
            <>
              <option value="Документы">Документы</option>
              <option value="Отчеты">Отчеты</option>
            </>
          ) : (
            <>
              <option value="Публичные данные">Публичные данные</option>
              <option value="Приватные данные">Приватные данные</option>
            </>
          )}
        </select>

        <select value={filters.type} onChange={(e) => setFilters({...filters, type: e.target.value})}>
          <option value="">Все типы</option>
          {activeTab === 'documents' ? (
            <>
              <option value="pdf">PDF</option>
              <option value="word">Word</option>
              <option value="excel">Excel</option>
              <option value="image">Изображения</option>
            </>
          ) : (
            <option value="dataset">Наборы данных</option>
          )}
        </select>

        <input type="date" value={filters.dateFrom} onChange={(e) => setFilters({...filters, dateFrom: e.target.value})} />
        <input type="date" value={filters.dateTo} onChange={(e) => setFilters({...filters, dateTo: e.target.value})} />

        <button className="btn btn-secondary" onClick={() => setFilters({ category: '', type: '', dateFrom: '', dateTo: '' })}>
          Сбросить фильтры
        </button>
      </div>

      {loading ? (
        <div className="loading-spinner">
          <div className="spinner"></div>
          <p>Загрузка...</p>
        </div>
      ) : (
        <div className="files-grid">
          {filteredItems.map(item => (
            <div key={`${activeTab}-${item.id}`} className="file-card">
              <div className="file-header">
                <span className="file-icon">{fileTypes[item.type]}</span>
                <div className="file-info">
                  <h4>{item.name}</h4>
                  <span className="file-category">{item.category}</span>
                  {item.template_name && (
                    <small className="template-info">Шаблон: {item.template_name}</small>
                  )}
                </div>
              </div>

              <div className="file-details">
                <p>Размер: {item.size}</p>
                <p>Дата: {item.date}</p>
                {item.isDataset && (
                  <>
                    <p>Полей: {item.fields.length}</p>
                    <p>Доступ: {item.is_public ? 'Публичный' : 'Приватный'}</p>
                  </>
                )}
              </div>

              <div className="file-actions">
                <button className="btn btn-sm btn-primary" onClick={() => handleDownload(item)}>
                  {item.isDataset ? 'Экспорт' : 'Скачать'}
                </button>
                
                {item.isDataset ? (
                  <button className="btn btn-sm btn-secondary" onClick={() => handleViewData(item)}>
                    Просмотр данных
                  </button>
                ) : (
                  <button className="btn btn-sm btn-secondary">Просмотр</button>
                )}
                
                <button className="btn btn-sm btn-danger" onClick={() => {
                  if (item.isDocument) {
                    setFileToDelete(item);
                  } else {
                    setRegistryToDelete(item);
                  }
                  setIsDeleteModalOpen(true);
                }}>
                  Удалить
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Модальное окно загрузки документов */}
      <Modal isOpen={isUploadModalOpen} onClose={() => setIsUploadModalOpen(false)} title="Загрузка документа" size="medium">
        <div>
          <p>Загрузка обычных файлов (PDF, Word, изображения и т.д.)</p>
          <FileUploader 
            onFileUpload={handleDocumentUpload} 
            accept=".pdf,.doc,.docx,.jpg,.jpeg,.png,.zip,.rar"
          />
        </div>
      </Modal>

      {/* Модальное окно обработки данных */}
      <Modal isOpen={isDataProcessModalOpen} onClose={() => setIsDataProcessModalOpen(false)} title="Обработка данных" size="large">
        <div>
          <p>Загрузка и обработка файлов данных (CSV, Excel) с созданием таблиц в БД</p>
          
          <div className="form-group">
            <label>Файл данных:</label>
            <input 
              type="file" 
              accept=".csv,.xlsx,.xls"
              onChange={(e) => setDataProcessConfig({...dataProcessConfig, file: e.target.files[0]})}
            />
          </div>

          <div className="form-group">
            <label>Техническое имя таблицы:</label>
            <input 
              type="text" 
              placeholder="my_traffic_data_2024"
              value={dataProcessConfig.table_name}
              onChange={(e) => setDataProcessConfig({...dataProcessConfig, table_name: e.target.value})}
            />
            <small>Используется в БД. Только латинские буквы, цифры и подчеркивания</small>
          </div>

          <div className="form-group">
            <label>Отображаемое название:</label>
            <input 
              type="text" 
              placeholder="Данные о трафике за 2024 год"
              value={dataProcessConfig.display_name}
              onChange={(e) => setDataProcessConfig({...dataProcessConfig, display_name: e.target.value})}
            />
          </div>

          <div className="form-group">
            <label>
              <input 
                type="checkbox"
                checked={dataProcessConfig.is_public}
                onChange={(e) => setDataProcessConfig({...dataProcessConfig, is_public: e.target.checked})}
              />
              Публичный доступ к данным
            </label>
          </div>

          <div className="modal-actions">
            <button className="btn btn-secondary" onClick={() => setIsDataProcessModalOpen(false)}>
              Отмена
            </button>
            <button className="btn btn-primary" onClick={handleDataProcess} disabled={!dataProcessConfig.file}>
              Обработать данные
            </button>
          </div>
        </div>
      </Modal>

      <ConfirmModal
        isOpen={isDeleteModalOpen}
        onClose={() => {
          setIsDeleteModalOpen(false);
          setFileToDelete(null);
          setRegistryToDelete(null);
        }}
        onConfirm={confirmDelete}
        title="Подтверждение удаления"
        message={`Вы уверены, что хотите удалить "${fileToDelete?.name || registryToDelete?.name}"?`}
      />
    </div>
  );
};

export default Files;