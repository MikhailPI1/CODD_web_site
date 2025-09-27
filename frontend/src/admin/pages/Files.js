import React, { useEffect, useState } from 'react';
import Modal from '../components/Modal';
import ConfirmModal from '../components/ConfirmModal';
import FileUploader from '../components/FileUploader';

const Files = () => {
  const [files, setFiles] = useState([]);
  const [filters, setFilters] = useState({ category: '', type: '', dateFrom: '', dateTo: '' });
  const [isUploadModalOpen, setIsUploadModalOpen] = useState(false);
  const [isDeleteModalOpen, setIsDeleteModalOpen] = useState(false);
  const [fileToDelete, setFileToDelete] = useState(null);
  const [loading, setLoading] = useState(false);
  const token = localStorage.getItem('access_token');

  const fileTypes = {
    excel: '📊',
    pdf: '📄',
    archive: '📦',
    image: '🖼️',
    word: '📝',
    other: '📎'
  };

  // Подгружаем файлы с бэка
  const fetchFiles = async () => {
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
        type: doc.file_type || 'other',
        size: `${(doc.file_size / (1024 * 1024)).toFixed(1)} МБ`,
        date: doc.uploaded_at.split('T')[0],
        category: 'Общее'
      })));
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchFiles();
  }, []);

  const filteredFiles = files.filter(file => 
    (!filters.category || file.category === filters.category) &&
    (!filters.type || file.type === filters.type) &&
    (!filters.dateFrom || file.date >= filters.dateFrom) &&
    (!filters.dateTo || file.date <= filters.dateTo)
  );

  // Загрузка файла на сервер
  const handleFileUpload = async (file) => {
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
      const newFile = await res.json();
      setFiles(prev => [...prev, {
        id: newFile.id,
        name: newFile.original_filename,
        type: newFile.file_type || 'other',
        size: `${(newFile.file_size / (1024 * 1024)).toFixed(1)} МБ`,
        date: newFile.uploaded_at.split('T')[0],
        category: 'Общее'
      }]);
      setIsUploadModalOpen(false);
      alert(`Файл "${file.name}" успешно загружен!`);
    } catch (err) {
      console.error(err);
      alert('Ошибка загрузки файла');
    }
  };

  // Удаление файла
  const confirmDelete = async () => {
    try {
      const res = await fetch(`http://localhost:8000/documents/${fileToDelete.id}`, {
        method: 'DELETE',
        headers: { Authorization: `Bearer ${token}` }
      });
      if (!res.ok) throw new Error('Ошибка при удалении');
      setFiles(prev => prev.filter(f => f.id !== fileToDelete.id));
      setIsDeleteModalOpen(false);
      setFileToDelete(null);
    } catch (err) {
      console.error(err);
      alert('Не удалось удалить файл');
    }
  };

  // Скачать файл
  const handleDownload = async (file) => {
    try {
      const res = await fetch(`http://localhost:8000/documents/download/${file.id}`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      if (!res.ok) throw new Error('Ошибка скачивания');

      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = file.name;
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (err) {
      console.error(err);
      alert('Не удалось скачать файл');
    }
  };

  return (
    <div className="admin-page">
      <div className="page-header">
        <h1>Управление файлами</h1>
        <button className="btn btn-primary" onClick={() => setIsUploadModalOpen(true)}>
          📤 Загрузить файл
        </button>
      </div>

      <div className="filters-section">
        <select value={filters.category} onChange={(e) => setFilters({...filters, category: e.target.value})}>
          <option value="">Все категории</option>
          <option value="Статистика">Статистика</option>
          <option value="Проекты">Проекты</option>
          <option value="Документация">Документация</option>
          <option value="Отчеты">Отчеты</option>
        </select>

        <select value={filters.type} onChange={(e) => setFilters({...filters, type: e.target.value})}>
          <option value="">Все типы</option>
          <option value="excel">Excel</option>
          <option value="pdf">PDF</option>
          <option value="archive">Архивы</option>
          <option value="image">Изображения</option>
        </select>

        <input type="date" value={filters.dateFrom} onChange={(e) => setFilters({...filters, dateFrom: e.target.value})} />
        <input type="date" value={filters.dateTo} onChange={(e) => setFilters({...filters, dateTo: e.target.value})} />

        <button className="btn btn-secondary" onClick={() => setFilters({ category: '', type: '', dateFrom: '', dateTo: '' })}>
          Сбросить фильтры
        </button>
      </div>

      {loading ? <p>Загрузка файлов...</p> : (
        <div className="files-grid">
          {filteredFiles.map(file => (
            <div key={file.id} className="file-card">
              <div className="file-header">
                <span className="file-icon">{fileTypes[file.type]}</span>
                <div className="file-info">
                  <h4>{file.name}</h4>
                  <span className="file-category">{file.category}</span>
                </div>
              </div>

              <div className="file-details">
                <p>Размер: {file.size}</p>
                <p>Дата: {file.date}</p>
                <p>Тип: {file.type}</p>
              </div>

              <div className="file-actions">
                <button className="btn btn-sm btn-primary" onClick={() => handleDownload(file)}>Скачать</button>
                <button className="btn btn-sm btn-secondary">Просмотр</button>
                <button className="btn btn-sm btn-danger" onClick={() => { setFileToDelete(file); setIsDeleteModalOpen(true); }}>Удалить</button>
              </div>
            </div>
          ))}
        </div>
      )}

      <Modal isOpen={isUploadModalOpen} onClose={() => setIsUploadModalOpen(false)} title="Загрузка файла" size="medium">
        <FileUploader onFileUpload={handleFileUpload} />
      </Modal>

      <ConfirmModal
        isOpen={isDeleteModalOpen}
        onClose={() => setIsDeleteModalOpen(false)}
        onConfirm={confirmDelete}
        title="Подтверждение удаления"
        message={`Вы уверены, что хотите удалить файл "${fileToDelete?.name}"?`}
      />
    </div>
  );
};

export default Files;
