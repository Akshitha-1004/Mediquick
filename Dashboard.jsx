version: '3.8'

services:
  mongodb:
    image: mongo:7.0
    container_name: mediquick_mongodb
    environment:
      MONGO_INITDB_ROOT_USERNAME: admin
      MONGO_INITDB_ROOT_PASSWORD: password
      MONGO_INITDB_DATABASE: mediquick
    ports:
      - "27017:27017"
    volumes:
      - mongodb_data:/data/db
    networks:
      - mediquick_network

  backend:
    build: ./backend
    container_name: mediquick_backend
    ports:
      - "8000:8000"
    environment:
      - MONGODB_URL=mongodb://admin:password@mongodb:27017
      - DATABASE_NAME=mediquick
    depends_on:
      - mongodb
    volumes:
      - ./backend:/app
    networks:
      - mediquick_network
    command: uvicorn main:app --host 0.0.0.0 --port 8000 --reload

volumes:
  mongodb_data:

networks:
  mediquick_network:
    driver: bridge