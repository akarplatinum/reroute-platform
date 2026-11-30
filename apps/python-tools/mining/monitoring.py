"""
Real-time monitoring for mining infrastructure

Tracks:
- API success rates
- Data quality metrics
- Cost tracking
- Performance
"""
import sqlite3
import json
import time
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from collections import defaultdict


@dataclass
class SourceMetrics:
    """Metrics for a data source"""
    source_name: str
    total_calls: int
    success_count: int
    failure_count: int
    success_rate_pct: float
    avg_response_time_ms: float
    total_cost_usd: float
    last_24h: bool = True


@dataclass
class FieldQuality:
    """Data quality metrics for a field"""
    table_name: str
    field_name: str
    total_records: int
    populated_count: int
    population_rate_pct: float
    avg_credibility: float


@dataclass
class SystemHealth:
    """Overall system health"""
    timestamp: str
    sources: List[SourceMetrics]
    field_quality: List[FieldQuality]
    total_cost_24h: float
    alerts: List[str]


class MonitoringSystem:
    """
    Real-time monitoring of mining operations
    
    Answers:
    - Which APIs are reliable?
    - What's our data quality?
    - How much are we spending?
    - What needs attention?
    """
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
    
    # ========================================================================
    # SOURCE RELIABILITY
    # ========================================================================
    
    def get_source_metrics(self, hours: int = 24) -> List[SourceMetrics]:
        """
        Get API success rates and performance
        
        Returns: Metrics per data source
        """
        query = """
            SELECT 
                source_name,
                COUNT(*) as total_calls,
                SUM(CASE WHEN success THEN 1 ELSE 0 END) as success_count,
                SUM(CASE WHEN NOT success THEN 1 ELSE 0 END) as failure_count,
                AVG(response_time_ms) as avg_response_time_ms,
                SUM(COALESCE(cost_usd, 0)) as total_cost_usd
            FROM data_source_log
            WHERE timestamp_utc >= datetime('now', '-' || ? || ' hours')
            GROUP BY source_name
            ORDER BY total_calls DESC
        """
        
        rows = self.conn.execute(query, (hours,)).fetchall()
        
        metrics = []
        for row in rows:
            success_rate = (row['success_count'] / row['total_calls'] * 100) if row['total_calls'] > 0 else 0
            
            metrics.append(SourceMetrics(
                source_name=row['source_name'],
                total_calls=row['total_calls'],
                success_count=row['success_count'],
                failure_count=row['failure_count'],
                success_rate_pct=round(success_rate, 2),
                avg_response_time_ms=round(row['avg_response_time_ms'], 2) if row['avg_response_time_ms'] else 0,
                total_cost_usd=round(row['total_cost_usd'], 4),
                last_24h=(hours == 24)
            ))
        
        return metrics
    
    def get_failure_breakdown(self, source_name: str, hours: int = 24) -> Dict[str, int]:
        """
        Get breakdown of failure reasons for a source
        
        Returns: {error_code: count}
        """
        query = """
            SELECT 
                error_message,
                COUNT(*) as count
            FROM data_source_log
            WHERE source_name = ?
                AND NOT success
                AND timestamp_utc >= datetime('now', '-' || ? || ' hours')
            GROUP BY error_message
            ORDER BY count DESC
        """
        
        rows = self.conn.execute(query, (source_name, hours)).fetchall()
        
        return {row['error_message']: row['count'] for row in rows}
    
    # ========================================================================
    # DATA QUALITY
    # ========================================================================
    
    def get_field_quality_metrics(self, table: str) -> List[FieldQuality]:
        """
        Get data quality metrics for all fields in a table
        
        Returns: Population rates, credibility scores
        """
        allowed_tables = ['product', 'marketplace_listing', 'brand']
        if table not in allowed_tables:
            raise ValueError(f"Table not allowed: {table}")
        
        # Get total record count
        total_query = f"SELECT COUNT(*) as total FROM {table}"
        total_records = self.conn.execute(total_query).fetchone()['total']
        
        # Get column names
        cols_query = f"PRAGMA table_info({table})"
        columns = self.conn.execute(cols_query).fetchall()
        
        metrics = []
        for col in columns:
            field_name = col['name']
            
            # Count non-null values
            count_query = f"""
                SELECT COUNT(*) as populated
                FROM {table}
                WHERE {field_name} IS NOT NULL
            """
            populated = self.conn.execute(count_query).fetchone()['populated']
            
            # Get average credibility from field_provenance
            cred_query = """
                SELECT AVG(credibility_score) as avg_cred
                FROM field_provenance
                WHERE entity_type = ? AND field_name = ?
            """
            cred_row = self.conn.execute(cred_query, (table, field_name)).fetchone()
            avg_credibility = cred_row['avg_cred'] if cred_row['avg_cred'] else 0.0
            
            population_rate = (populated / total_records * 100) if total_records > 0 else 0
            
            metrics.append(FieldQuality(
                table_name=table,
                field_name=field_name,
                total_records=total_records,
                populated_count=populated,
                population_rate_pct=round(population_rate, 2),
                avg_credibility=round(avg_credibility, 3)
            ))
        
        return metrics
    
    # ========================================================================
    # COST TRACKING
    # ========================================================================
    
    def get_total_cost(self, hours: int = 24) -> float:
        """Get total cost across all sources"""
        query = """
            SELECT SUM(COALESCE(cost_usd, 0)) as total
            FROM data_source_log
            WHERE timestamp_utc >= datetime('now', '-' || ? || ' hours')
        """
        
        row = self.conn.execute(query, (hours,)).fetchone()
        return round(row['total'], 4) if row['total'] else 0.0
    
    def get_cost_per_product(self, product_count: int, hours: int = 24) -> float:
        """Calculate cost per product mined"""
        total_cost = self.get_total_cost(hours)
        
        if product_count > 0:
            return round(total_cost / product_count, 6)
        
        return 0.0
    
    # ========================================================================
    # ALERTS
    # ========================================================================
    
    def check_alerts(self) -> List[str]:
        """
        Check for issues that need attention
        
        Returns: List of alert messages
        """
        alerts = []
        
        # Check source success rates
        sources = self.get_source_metrics(hours=24)
        for source in sources:
            if source.success_rate_pct < 50:
                alerts.append(
                    f"⚠️  {source.source_name}: Low success rate ({source.success_rate_pct}%)"
                )
        
        # Check high costs
        total_cost = self.get_total_cost(hours=24)
        if total_cost > 100:  # $100/day threshold
            alerts.append(f"💰 High cost: ${total_cost}/day")
        
        # Check field population (critical fields)
        critical_fields = [
            ('product', 'name_canonical'),
            ('product', 'upc'),
            ('marketplace_listing', 'price_cents'),
        ]
        
        for table, field in critical_fields:
            metrics = self.get_field_quality_metrics(table)
            field_metric = next((m for m in metrics if m.field_name == field), None)
            
            if field_metric and field_metric.population_rate_pct < 90:
                alerts.append(
                    f"📊 {table}.{field}: Low population ({field_metric.population_rate_pct}%)"
                )
        
        # Check for recent errors
        error_query = """
            SELECT COUNT(*) as recent_errors
            FROM data_source_log
            WHERE NOT success
                AND timestamp_utc >= datetime('now', '-1 hour')
        """
        recent_errors = self.conn.execute(error_query).fetchone()['recent_errors']
        
        if recent_errors > 100:
            alerts.append(f"🚨 High error rate: {recent_errors} errors in last hour")
        
        return alerts
    
    # ========================================================================
    # DASHBOARD
    # ========================================================================
    
    def get_system_health(self) -> SystemHealth:
        """
        Get comprehensive system health snapshot
        
        Returns: All monitoring data in one object
        """
        sources = self.get_source_metrics(hours=24)
        
        # Get field quality for main tables
        field_quality = []
        for table in ['product', 'marketplace_listing', 'brand']:
            try:
                field_quality.extend(self.get_field_quality_metrics(table))
            except:
                pass  # Table might not exist yet
        
        total_cost = self.get_total_cost(hours=24)
        alerts = self.check_alerts()
        
        return SystemHealth(
            timestamp=datetime.utcnow().isoformat(),
            sources=sources,
            field_quality=field_quality,
            total_cost_24h=total_cost,
            alerts=alerts
        )
    
    def print_dashboard(self):
        """Print monitoring dashboard to console"""
        health = self.get_system_health()
        
        print("\n" + "="*80)
        print(f"REROUTE MINING SYSTEM HEALTH - {health.timestamp}")
        print("="*80)
        
        # Alerts
        if health.alerts:
            print("\n🚨 ALERTS:")
            for alert in health.alerts:
                print(f"  {alert}")
        else:
            print("\n✅ No alerts")
        
        # Source Reliability
        print("\n📡 DATA SOURCE RELIABILITY (24h):")
        print(f"{'Source':<30} {'Calls':>8} {'Success':>8} {'Cost':>10} {'Avg Time':>10}")
        print("-" * 80)
        
        for source in health.sources:
            print(
                f"{source.source_name:<30} "
                f"{source.total_calls:>8} "
                f"{source.success_rate_pct:>7.1f}% "
                f"${source.total_cost_usd:>9.4f} "
                f"{source.avg_response_time_ms:>9.0f}ms"
            )
        
        # Data Quality
        print("\n📊 DATA QUALITY:")
        print(f"{'Table.Field':<40} {'Population':>12} {'Credibility':>12}")
        print("-" * 80)
        
        # Show only important fields
        important = [m for m in health.field_quality if m.population_rate_pct > 0]
        for metric in sorted(important, key=lambda m: m.population_rate_pct, reverse=True)[:15]:
            print(
                f"{metric.table_name}.{metric.field_name:<35} "
                f"{metric.population_rate_pct:>10.1f}% "
                f"{metric.avg_credibility:>12.3f}"
            )
        
        # Cost Summary
        print(f"\n💰 TOTAL COST (24h): ${health.total_cost_24h:.4f}")
        
        print("="*80 + "\n")
    
    def export_json(self, filepath: str):
        """Export system health to JSON file"""
        health = self.get_system_health()
        
        with open(filepath, 'w') as f:
            json.dump(asdict(health), f, indent=2, default=str)
        
        print(f"Monitoring data exported to: {filepath}")


# ============================================================================
# CLI
# ============================================================================

def main():
    """Run monitoring dashboard"""
    import sys
    
    db_path = sys.argv[1] if len(sys.argv) > 1 else './data/reroute.db'
    
    monitor = MonitoringSystem(db_path)
    monitor.print_dashboard()
    
    # Export to JSON
    monitor.export_json('./logs/monitoring-latest.json')


if __name__ == '__main__':
    main()
