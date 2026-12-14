-- Só leitura. Verifica o perfil predefinido por conta ativa segundo a configuração padrão do Martelo.
-- Contas com host específico ou acesso direto exigem validação separada.
WITH cobertura AS (
 SELECT u.id,
 MAX(CASE WHEN a.account_locked='N' AND a.password_expired='N'
 AND r.FROM_USER IN ('martelo_normal','martelo_admin')
 AND d.DEFAULT_ROLE_USER IS NOT NULL AND FIND_IN_SET('Select',t.Table_priv)>0
 AND FIND_IN_SET('Insert',t.Table_priv)>0 THEN 1 ELSE 0 END) AS confirmado
 FROM martelo_v3.users u
 LEFT JOIN mysql.user a ON BINARY a.User=BINARY u.username AND a.Host='%'
 LEFT JOIN mysql.role_edges r ON r.TO_USER=a.User AND r.TO_HOST=a.Host
 LEFT JOIN mysql.default_roles d ON d.USER=a.User AND d.HOST=a.Host
 AND d.DEFAULT_ROLE_USER=r.FROM_USER AND d.DEFAULT_ROLE_HOST=r.FROM_HOST
 LEFT JOIN mysql.tables_priv t ON t.User=r.FROM_USER AND t.Host=r.FROM_HOST
 AND t.Db='martelo_v3' AND t.Table_name='orcamento_retratos'
 WHERE u.is_active=1 GROUP BY u.id
)
SELECT COUNT(*) AS ativos, SUM(confirmado) AS confirmados,
 GROUP_CONCAT(IF(confirmado=0,id,NULL) ORDER BY id) AS ids_para_rever FROM cobertura;
