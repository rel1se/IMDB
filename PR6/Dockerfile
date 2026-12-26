FROM postgres:17
RUN apt-get update && apt-get install -y --no-install-recommends make && rm -rf /var/lib/apt/lists/*
COPY typo/ /lab/typo/
COPY sql/ /lab/sql/
COPY step /lab/step
RUN chmod +x /lab/step && ln -s /lab/step /usr/local/bin/step
ENV POSTGRES_DB=postgres PGUSER=postgres PGDATABASE=postgres
WORKDIR /lab
