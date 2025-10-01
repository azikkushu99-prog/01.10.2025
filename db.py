import sqlite3
import json
from typing import Optional, Dict, Any


class Database:
    def __init__(self, db_path: str = "yoga_bot.db"):
        self.db_path = db_path
        self.init_db()

    def init_db(self):
        """Инициализация базы данных"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            # Таблица для хранения информации об асанах
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS poses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    pose_number INTEGER UNIQUE NOT NULL,
                    module TEXT NOT NULL,
                    title TEXT,
                    description TEXT,
                    photo_file_id TEXT,
                    limitations TEXT,
                    lead_ups TEXT,
                    alignment TEXT,
                    simplifications TEXT,
                    biomechanics TEXT,
                    injuries TEXT,
                    adjustments TEXT,
                    benefits TEXT,
                    complications TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')

            # Проверяем существование всех столбцов и добавляем их если нужно
            columns_to_add = [
                'limitations', 'lead_ups', 'alignment', 'simplifications',
                'biomechanics', 'injuries', 'adjustments', 'benefits', 'complications'
            ]

            for column in columns_to_add:
                try:
                    cursor.execute(f"ALTER TABLE poses ADD COLUMN {column} TEXT")
                except sqlite3.OperationalError:
                    # Столбец уже существует
                    pass

            # Создаем начальные записи для асан (1-73)
            cursor.execute('SELECT COUNT(*) FROM poses')
            if cursor.fetchone()[0] == 0:
                self._create_initial_poses(cursor)

            conn.commit()

    def _create_initial_poses(self, cursor):
        """Создание начальных записей асан"""
        # Модуль 2: 1-13
        for i in range(1, 14):
            cursor.execute(
                'INSERT INTO poses (pose_number, module, title, description) VALUES (?, ?, ?, ?)',
                (i, '2', f'Асана {i}', f'Описание асаны {i} будет добавлено позже.')
            )

        # Модуль 3: 14-24
        for i in range(14, 25):
            cursor.execute(
                'INSERT INTO poses (pose_number, module, title, description) VALUES (?, ?, ?, ?)',
                (i, '3', f'Асана {i}', f'Описание асаны {i} будет добавлено позже.')
            )

        # Модуль 4: 25-39
        for i in range(25, 40):
            cursor.execute(
                'INSERT INTO poses (pose_number, module, title, description) VALUES (?, ?, ?, ?)',
                (i, '4', f'Асана {i}', f'Описание асаны {i} будет добавлено позже.')
            )

        # Модуль 5: 40-52
        for i in range(40, 53):
            cursor.execute(
                'INSERT INTO poses (pose_number, module, title, description) VALUES (?, ?, ?, ?)',
                (i, '5', f'Асана {i}', f'Описание асаны {i} будет добавлено позже.')
            )

        # Модуль 6: 53-66
        for i in range(53, 67):
            cursor.execute(
                'INSERT INTO poses (pose_number, module, title, description) VALUES (?, ?, ?, ?)',
                (i, '6', f'Асана {i}', f'Описание асаны {i} будет добавлено позже.')
            )

        # Модуль 7-8: 67-73
        for i in range(67, 74):
            cursor.execute(
                'INSERT INTO poses (pose_number, module, title, description) VALUES (?, ?, ?, ?)',
                (i, '7-8', f'Асана {i}', f'Описание асаны {i} будет добавлено позже.')
            )

    def get_pose(self, pose_number: int) -> Optional[Dict[str, Any]]:
        """Получить информацию об асане по номеру"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM poses WHERE pose_number = ?', (pose_number,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def update_pose(self, pose_number: int, title: str, description: str, photo_file_id: str = None):
        """Обновить информацию об асане"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            if photo_file_id is not None:
                cursor.execute('''
                    UPDATE poses 
                    SET title = ?, description = ?, photo_file_id = ?, updated_at = CURRENT_TIMESTAMP 
                    WHERE pose_number = ?
                ''', (title, description, photo_file_id, pose_number))
            else:
                cursor.execute('''
                    UPDATE poses 
                    SET title = ?, description = ?, updated_at = CURRENT_TIMESTAMP 
                    WHERE pose_number = ?
                ''', (title, description, pose_number))
            conn.commit()

    def update_pose_section(self, pose_number: int, section: str, text: str):
        """Обновить конкретный раздел асаны"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()

            # Обновленный список валидных разделов
            valid_sections = [
                'limitations', 'lead_ups', 'alignment', 'simplifications',
                'biomechanics', 'injuries', 'adjustments', 'benefits', 'complications'
            ]

            if section not in valid_sections:
                raise ValueError(f"Неверный раздел: {section}")

            cursor.execute(f'''
                UPDATE poses 
                SET {section} = ?, updated_at = CURRENT_TIMESTAMP 
                WHERE pose_number = ?
            ''', (text, pose_number))
            conn.commit()

    def delete_pose_photo(self, pose_number: int):
        """Удалить фото асаны"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('''
                UPDATE poses 
                SET photo_file_id = NULL, updated_at = CURRENT_TIMESTAMP 
                WHERE pose_number = ?
            ''', (pose_number,))
            conn.commit()

    def get_all_pose_numbers(self) -> list:
        """Получить все номера асан"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT pose_number FROM poses ORDER BY pose_number')
            return [row[0] for row in cursor.fetchall()]


# Создаем экземпляр базы данных
db = Database()