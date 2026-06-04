
# Проверка MongoDB

## Подключение
```bash
docker exec -it wp_labs_mongo mongosh -u student -p student_secure_password --authenticationDatabase admin
```

## Проверка
```javascript
show dbs
use wp_labs
show collections
```

## Проверка документов
```javascript
db.users.find().pretty()
db.items.find().pretty()
db.holidays.find().pretty()
```
## Проверка файла
```javascript
db.files.findOne(
  { _id: "11721834-726a-49d5-bd73-fe0024097633" },
  { original_name: 1, is_avatar: 1, deleted_at: 1 }
)
```
## Ссылается ли пользователь на этот файл
```javascript
db.users.find(
  { avatar_file_id: "11721834-726a-49d5-bd73-fe0024097633" },
  { email: 1, display_name: 1, avatar_file_id: 1 }
).pretty()
```

## Ссылается ли пользователь на этот файл
```javascript
db.users.find(
  { avatar_file_id: "11721834-726a-49d5-bd73-fe0024097633" },
  { email: 1, display_name: 1, avatar_file_id: 1 }
).pretty()
```